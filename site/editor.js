// The textarea always holds Typst. The font handles all the math.
const editor = document.querySelector('#editor');
const formula = document.querySelector('#formula');
const mirror = document.querySelector('#mirror');
const copy = document.querySelector('#copy');
const reset = document.querySelector('#reset');
const statusText = document.querySelector('[role=status]');
const source = document.querySelector('#source');
const typeset = document.querySelector('#typeset');
const restore = document.querySelector('#restore');
const share = document.querySelector('#share');
const linkField = document.querySelector('#link-field');

// Keep a single draft in memory across any number of example clicks.
let edited = false;
let draft;

// A physical newline ends a browser shaping run. For a single equation
// only, let the preview see it as Typst whitespace. The editable source,
// quoted strings, separate equations and clipboard are never rewritten.
function previewLine(value) {
  const equation = value.trim();
  if (!equation.includes('\n') || !/^\$(?:[^"$]|"[^"\n]*")+\$$/.test(equation)) return value;
  return equation.replace(/[ \t]*\n[ \t]*/g, ' ');
}

// The browser loads only the family in use until Compare all is opened.
// Keep metrics and browser-specific hints with each face. A fallback that
// works for one family's spacing can be wrong for another.
const variant = document.querySelector('#variant');
const families = new Map(Array.from(variant.options, option => [option.value, option]));
const faceCache = new Map();
const comparison = document.querySelector('#compare');
const compareToggle = document.querySelector('#compare-toggle');
const cards = new Map();
let currentFace;

function useSource(message) {
  const warning = document.querySelector('#font-error');
  warning.textContent = message;
  source.checked = true;
  typeset.disabled = true;
  updateMirror();
  warning.hidden = false;
}

function loadFace(option) {
  const { family } = option.dataset;
  if (faceCache.has(family)) return faceCache.get(family);
  const loading = document.fonts.load('32px ' + family, '$a/b$').then(async faces => {
    if (!faces.length) throw Error('Missing font');
    const pen = document.createElement('canvas').getContext('2d');
    const padding = TypFontPreview.padding(family);
    if (!pen) return { family, padding };
    pen.font = '100px ' + family;

    // Adapted from TexFont's width probe. Some WebKit versions measure a
    // line by the source width but paint the much narrower typeset glyphs.
    const probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre';
    probe.style.font = pen.font;
    probe.textContent = '$frac(a, b)$';
    document.body.append(probe);
    const sourceWidths = probe.getBoundingClientRect().width > 2 * pen.measureText(probe.textContent).width;
    probe.remove();
    if (flattensFraction(pen)) {
      try {
        const draw = await vectorPreview(previewFont(option.dataset.file));
        return { family, draw };
      } catch {
        return { family, flat: true };
      }
    }
    return { family, padding, pen, sourceWidths };
  });
  faceCache.set(family, loading);
  return loading;
}

function applyFace(element, face) {
  element.style.setProperty('--typfont', face.family);
  // Generated content never enters the DOM, selection, clipboard or links.
  element.style.setProperty('--preview-padding', face.padding ? JSON.stringify(face.padding) : 'none');
}

// In affected engines use a separate, nonselectable preview. The variation
// selector requests full shaping for spaces. It never enters the textarea,
// example code, clipboard, shared URL or draft.
function fitPreview(preview, text, face = currentFace) {
  preview.classList.toggle('fit', !!(face?.sourceWidths || face?.draw));
  preview.style.removeProperty('--ink-height');
  if (face?.draw) return face.draw(preview, text);
  if (!face?.sourceWidths) {
    preview.textContent = text;
    return;
  }
  const lines = text.split('\n').map(line => {
    const ink = document.createElement('i');
    ink.textContent = '\uFE0E' + line;
    ink.style.width = (face.pen.measureText(ink.textContent).width / 100) + 'em';
    return ink;
  });
  preview.replaceChildren(...lines);
}

function lineHeight(text, face = currentFace) {
  let height = 3;
  for (const line of text.split('\n')) {
    if (!line.includes('$')) continue;
    // Some canvas implementations report text metrics for multi-word
    // expressions. Leave room for explicit row breaks in that case too.
    const rows = (line.match(/\\ +|;/g) || []).length;
    height = Math.max(height, 2.2 + 1.8 * rows);
    if (face?.pen) {
      const m = face.pen.measureText(line + face.padding);
      // Centered lines have more space above the baseline than below it.
      height = Math.max(height, m.actualBoundingBoxAscent / 50, m.actualBoundingBoxDescent / 50 + 1);
    }
  }
  return Math.min(40, height);
}

function updateCard(card, text) {
  if (!card.face || card.face.flat) return;
  card.ink.style.setProperty('--math-height', lineHeight(text, card.face));
  fitPreview(card.ink, text, card.face);
}

function markSelected() {
  for (const [id, card] of cards) {
    const selected = id === variant.value;
    card.button.textContent = selected ? 'In use' : 'Use font';
    card.button.disabled = selected;
    card.button.setAttribute('aria-label', card.button.textContent + ' · ' + families.get(id).text);
  }
}

async function selectFamily() {
  const option = families.get(variant.value);
  const { file } = option.dataset;
  editor.setAttribute('aria-busy', 'true');
  document.documentElement.classList.add('loading-family');
  markSelected();

  // Keep the installation instructions in sync even if rendering fails.
  document.querySelector('#installed-family').textContent = 'TypFont ' + option.text;
  for (const [id, extension] of [['#desktop', '.otf'], ['#web', '.woff2']]) {
    const link = document.querySelector(id);
    link.href = './' + file + extension;
    link.textContent = file + extension;
  }
  document.querySelector('#web-file').textContent = file + '.woff2';

  const face = await loadFace(option).catch(() => null);
  // A slower request may finish after the user has picked another family.
  if (variant.value !== option.value) return;
  editor.setAttribute('aria-busy', 'false');
  document.documentElement.classList.remove('loading-family');
  document.querySelector('#vector-note').hidden = !face?.draw;
  currentFace = face;
  editor.classList.toggle('split', !!(face?.padding || face?.sourceWidths || face?.draw));
  if (!face) {
    useSource('TypFont ' + option.text + ' couldn’t load. Choose another font or reload the page to retry.');
    return;
  }

  applyFace(document.documentElement, face);
  if (face.flat) {
    useSource('This browser draws stacked symbols on top of each other. You can edit and copy the source here, or try Chromium or Firefox for a preview.');
    return;
  }
  if (typeset.disabled) typeset.checked = true;
  typeset.disabled = false;
  document.querySelector('#font-error').hidden = true;
  for (const preview of document.querySelectorAll('.samples span, #results span')) {
    const text = preview.nextElementSibling.textContent;
    fitPreview(preview, preview.closest('#results') ? '$' + text + '$' : text);
  }
  updateMirror();
}

function createCard(option) {
  const article = document.querySelector('#specimen-template').content.firstElementChild.cloneNode(true);
  const button = article.querySelector('button');
  const loading = article.querySelector('.loading');
  const card = { button, ink: article.querySelector('.comparison-ink') };
  cards.set(option.value, card);
  article.querySelector('h3').textContent = option.text;
  article.dataset.variant = option.value;
  button.addEventListener('click', () => {
    variant.value = option.value;
    selectFamily();
    variant.focus();
  });
  document.querySelector('#specimens').append(article);
  loadFace(option).then(face => {
    card.face = face;
    applyFace(article, face);
    const specimen = article.querySelector('.specimen');
    if (!face.flat) fitPreview(specimen, specimen.textContent, face);
    if (face.flat) {
      loading.textContent = 'Math preview unavailable in this browser.';
      card.ink.hidden = true;
    } else {
      loading.hidden = true;
      updateCard(card, previewLine(formula.value));
    }
    article.querySelector('.rendering').hidden = false;
  }, () => {
    loading.textContent = 'This font couldn’t load. Reload the page to retry.';
    button.hidden = true;
  });
}

function toggleComparison() {
  comparison.hidden = !comparison.hidden;
  compareToggle.setAttribute('aria-expanded', String(!comparison.hidden));
  compareToggle.querySelector('span').textContent = comparison.hidden ? 'Compare all' : 'Hide all';
  if (comparison.hidden) {
    compareToggle.focus();
    return;
  }
  if (!cards.size) {
    families.forEach(createCard);
    markSelected();
  } else {
    const text = previewLine(formula.value);
    for (const card of cards.values()) updateCard(card, text);
  }
  document.querySelector('#compare-title').focus({ preventScroll: true });
  comparison.scrollIntoView({ block: 'nearest' });
}

function updateMirror() {
  const value = formula.value;
  const preview = previewLine(value);
  const joined = preview !== value && !typeset.disabled;
  if (joined) source.checked = true;
  editor.classList.toggle('joined', joined);
  editor.style.setProperty('--math-height', lineHeight(preview));
  fitPreview(mirror, preview);
  if (!comparison.hidden) {
    for (const card of cards.values()) updateCard(card, preview);
  }
  mirror.scrollLeft = source.checked || editor.classList.contains('split') ? 0 : mirror.scrollWidth;
  mirror.scrollTop = mirror.scrollHeight;
  linkField.hidden = true;
}

function show(text, asSource = false) {
  if (asSource || typeset.disabled) source.checked = true;
  else typeset.checked = true;
  formula.value = text;
  formula.setSelectionRange(text.length, text.length);
  formula.focus({ preventScroll: true });
  updateMirror();
  editor.scrollIntoView({ block: 'nearest' });
}

function loadExample(text) {
  if (edited) {
    draft = { text: formula.value, asSource: source.checked,
              start: formula.selectionStart, end: formula.selectionEnd };
    restore.hidden = false;
    edited = false;
  }
  show(text);
}

formula.addEventListener('input', () => {
  edited = true;
  updateMirror();
});

restore.addEventListener('click', () => {
  show(draft.text, draft.asSource);
  formula.setSelectionRange(draft.start, draft.end);
  edited = true;
  draft = undefined;
  restore.hidden = true;
});
reset.addEventListener('click', () => loadExample(formula.defaultValue));
updateMirror();
reset.hidden = false;
mirror.parentElement.hidden = false;

if (document.fonts) {
  variant.addEventListener('change', selectFamily);
  compareToggle.addEventListener('click', toggleComparison);
  document.querySelector('#close-compare').addEventListener('click', toggleComparison);
  document.querySelector('.family-controls').hidden = false;
  // WebKit may resolve load() to an empty array while applying the stylesheet.
  document.documentElement.classList.add('loading-family');
  document.fonts.ready.then(selectFamily);
}

let timeout;
function announce(message) {
  clearTimeout(timeout);
  statusText.textContent = message;
  timeout = setTimeout(() => { statusText.textContent = ''; }, 3500);
}

copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(formula.value);
    announce('Source copied');
  } catch {
    // Clipboard access may be unavailable when running from a local file.
    source.checked = true;
    formula.focus();
    formula.select();
    announce('Text selected. Use your Copy command.');
  }
});

// A link is made only on request. Do not expose file paths or preserve
// unrelated query parameters. Fragments stay client-side on page loads.
const prefix = '#typst=';
const maxEncodedLength = 4096;
function openLink() {
  if (!location.hash.startsWith(prefix)) return;
  const [encoded, id = 'libertinus', ...extra] = location.hash.slice(prefix.length).split('&font=');
  if (!families.has(id) || extra.length) return announce('This link contains an unknown font.');
  if (encoded.length > maxEncodedLength) return announce('This link is too long to open.');
  try {
    const text = decodeURIComponent(encoded);
    if (variant.value !== id) {
      variant.value = id;
      if (document.fonts) selectFamily();
    }
    loadExample(text);
    edited = true;
  } catch {
    announce('This link contains invalid text.');
  }
}

if (location.protocol === 'https:' || location.protocol === 'http:') {
  share.hidden = false;
  share.addEventListener('click', async () => {
    const encoded = encodeURIComponent(formula.value);
    if (encoded.length > maxEncodedLength) return announce('Too long for a link. Copy the source instead.');
    const suffix = variant.value === 'libertinus' ? '' : '&font=' + variant.value;
    const link = location.origin + location.pathname + prefix + encoded + suffix;
    try {
      await navigator.clipboard.writeText(link);
      announce('Link copied. It includes your source.');
    } catch {
      linkField.value = link;
      linkField.hidden = false;
      linkField.focus();
      linkField.select();
      announce('Link selected. Use your Copy command.');
    }
  });
  window.addEventListener('hashchange', openLink);
  openLink();
}

for (const sample of document.querySelectorAll('.samples > div')) {
  const button = document.createElement('button');
  button.type = 'button';
  button.setAttribute('aria-label', 'Try ' + sample.querySelector('h3').textContent.toLowerCase());
  button.textContent = 'Try';
  button.addEventListener('click', () => loadExample(sample.querySelector('code').textContent));
  sample.append(button);
}
document.querySelector('#examples p').hidden = false;

const finder = document.querySelector('#symbols');
const index = document.querySelector('#symbol-index').textContent;
if (index.startsWith('{')) {
  const entries = Object.entries(JSON.parse(index));
  const search = finder.querySelector('input');
  const results = document.querySelector('#results');
  const more = document.querySelector('#more');
  const matches = document.querySelector('#matches');
  const batch = 16;
  let names = [];

  function showMore() {
    const start = results.childElementCount;
    for (const name of names.slice(start, start + batch)) {
      const button = document.createElement('button');
      const preview = document.createElement('span');
      const spelling = document.createElement('code');
      const value = '$' + name + '$';
      preview.setAttribute('aria-hidden', 'true');
      fitPreview(preview, value);
      spelling.textContent = name;
      button.type = 'button';
      button.append(preview, spelling);
      button.addEventListener('click', () => loadExample(value));
      results.append(button);
    }
    more.hidden = results.childElementCount >= names.length;
    if (start) results.children[start].focus();
  }

  function find() {
    const query = search.value.trim();
    const key = query.toLowerCase();
    // Prefer exact spellings, then prefixes, then other names for the glyph.
    function rank([name, aliases]) {
      if (!key || name === query) return 0;
      if (name.toLowerCase().startsWith(key)) return 1;
      if (name.toLowerCase().includes(key) || aliases.startsWith(query)) return 2;
      if (aliases.includes(query)) return 3;
      return 4;
    }
    names = entries.filter(entry => rank(entry) < 4)
      .sort((a, b) => rank(a) - rank(b)).map(([name]) => name);
    matches.textContent = names.length + (names.length === 1 ? ' spelling' : ' spellings');
    results.replaceChildren();
    showMore();
  }

  finder.addEventListener('toggle', () => {
    if (finder.open && !results.childElementCount) find();
  });
  search.addEventListener('input', find);
  more.addEventListener('click', showMore);
  finder.hidden = false;
}
