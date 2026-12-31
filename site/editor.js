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

// Adapted from TexFont's width probe. Some WebKit versions measure a
// line by the source width but paint the much narrower typeset glyphs.
const pen = document.createElement('canvas').getContext('2d');
let sourceWidths = false;
let padding = '';

function useSource(message) {
  const warning = document.querySelector('#font-error');
  if (message) warning.textContent = message;
  source.checked = true;
  typeset.disabled = true;
  updateMirror();
  warning.hidden = false;
}

// WPE WebKit can measure a stacked fraction correctly yet draw all three
// parts on a single baseline. Test the ink of a fixed sample, never user text.
function flattensFraction() {
  pen.fillText('$a/b$', 10, 100);
  try {
    const pixels = pen.getImageData(0, 0, 100, 150).data;
    let first = 150, last = -1;
    for (let i = 3; i < pixels.length; i += 4) {
      if (pixels[i] < 128) continue;
      const y = Math.floor(i / 400);
      first = Math.min(first, y);
      last = y;
    }
    return last > first && last - first < 80;
  } catch {
    return false; // The browser may block canvas reads.
  }
}

function checkMetrics() {
  if (!pen) return;
  pen.font = '100px TypFont';
  padding = TypFontPreview.padding();
  if (padding) {
    // Generated content gives the shaper extra room without adding hidden
    // characters to the DOM, selections, clipboard or links.
    document.documentElement.style.setProperty('--preview-padding', JSON.stringify(padding));
    editor.classList.add('split');
  }
  const probe = document.createElement('span');
  probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:100px TypFont';
  probe.textContent = '$frac(a, b)$';
  document.body.append(probe);
  sourceWidths = probe.getBoundingClientRect().width > 2 * pen.measureText(probe.textContent).width;
  probe.remove();
  if (sourceWidths) {
    if (flattensFraction()) {
      sourceWidths = false;
      useSource('This browser draws stacked symbols on top of each other. You can edit and copy the source here, or try Chromium or Firefox for a preview.');
      return;
    }
    editor.classList.add('split');
    for (const preview of document.querySelectorAll('.samples span, #results span')) {
      fitPreview(preview, preview.textContent);
    }
  }
  updateMirror();
}

// In affected engines use a separate, nonselectable preview. The variation
// selector requests full shaping for spaces. It never enters the textarea,
// example code, clipboard, shared URL or draft.
function fitPreview(preview, text) {
  if (!sourceWidths) {
    preview.textContent = text;
    return;
  }
  const lines = text.split('\n').map(line => {
    const ink = document.createElement('i');
    ink.textContent = '\uFE0E' + line;
    ink.style.width = (pen.measureText(ink.textContent).width / 100) + 'em';
    return ink;
  });
  preview.classList.add('fit');
  preview.replaceChildren(...lines);
}

function lineHeight(text) {
  let height = 3;
  for (const line of text.split('\n')) {
    if (!line.includes('$')) continue;
    // Some canvas implementations report text metrics for multi-word
    // expressions. Leave room for explicit row breaks in that case too.
    const rows = (line.match(/\\ +|;/g) || []).length;
    height = Math.max(height, 2.2 + 1.8 * rows);
    if (pen && pen.font.includes('TypFont')) {
      const m = pen.measureText(line + padding);
      // Centered lines have more space above the baseline than below it.
      height = Math.max(height, m.actualBoundingBoxAscent / 50, m.actualBoundingBoxDescent / 50 + 1);
    }
  }
  return Math.min(40, height);
}

function updateMirror() {
  const value = formula.value;
  const preview = previewLine(value);
  const joined = preview !== value && !typeset.disabled;
  if (joined) source.checked = true;
  editor.classList.toggle('joined', joined);
  editor.style.setProperty('--math-height', lineHeight(preview));
  fitPreview(mirror, preview);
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
  // WebKit can initially resolve load() to an empty FontFace array while
  // the stylesheet is still being applied.
  document.fonts.ready.then(() => document.fonts.load('32px TypFont', '$a/b$'))
    .then(faces => faces.length ? checkMetrics() : useSource(), () => useSource());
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
  const encoded = location.hash.slice(prefix.length);
  if (encoded.length > maxEncodedLength) return announce('This link is too long to open.');
  try {
    loadExample(decodeURIComponent(encoded));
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
    const link = location.origin + location.pathname + prefix + encoded;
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
