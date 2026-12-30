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

function updateMirror() {
  const value = formula.value;
  const preview = previewLine(value);
  const joined = preview !== value && !typeset.disabled;
  if (joined) source.checked = true;
  editor.classList.toggle('joined', joined);
  const breaks = preview.includes('$') ? (preview.match(/\\ +/g) || []).length : 0;
  const height = breaks ? Math.min(16, 2.2 + 1.8 * breaks) : 3;
  editor.style.setProperty('--math-height', height);
  mirror.textContent = preview;
  mirror.scrollLeft = mirror.scrollWidth;
  mirror.scrollTop = mirror.scrollHeight;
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
    draft = { text: formula.value, asSource: source.checked };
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
  edited = true;
  draft = undefined;
  restore.hidden = true;
});
reset.addEventListener('click', () => loadExample(formula.defaultValue));
updateMirror();
reset.hidden = false;
mirror.parentElement.hidden = false;

if (document.fonts) {
  document.fonts.load('32px TypFont').then(faces => {
    if (!faces.length) throw new Error('TypFont unavailable');
  }).catch(() => {
    source.checked = true;
    typeset.disabled = true;
    updateMirror();
    document.querySelector('#font-error').hidden = false;
  });
}

let timeout;
copy.addEventListener('click', async () => {
  clearTimeout(timeout);
  try {
    await navigator.clipboard.writeText(formula.value);
    statusText.textContent = 'Source copied';
  } catch {
    // Clipboard access may be unavailable when running from a local file.
    source.checked = true;
    formula.focus();
    formula.select();
    statusText.textContent = 'Text selected. Use your Copy command.';
  }
  timeout = setTimeout(() => { statusText.textContent = ''; }, 2400);
});

for (const sample of document.querySelectorAll('.samples > div')) {
  const button = document.createElement('button');
  button.type = 'button';
  button.setAttribute('aria-label', 'Try ' + sample.querySelector('h3').textContent.toLowerCase());
  button.append(document.querySelector('nav svg').cloneNode(true));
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
      preview.textContent = value;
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
