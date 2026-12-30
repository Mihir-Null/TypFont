// The textarea always holds Typst. The font handles all the math.
const editor = document.querySelector('#editor');
const formula = document.querySelector('#formula');
const mirror = document.querySelector('#mirror');
const copy = document.querySelector('#copy');
const reset = document.querySelector('#reset');
const statusText = document.querySelector('[role=status]');
const source = document.querySelector('#source');
const typeset = document.querySelector('#typeset');

function updateMirror() {
  mirror.textContent = formula.value;
  mirror.scrollLeft = mirror.scrollWidth;
  mirror.scrollTop = mirror.scrollHeight;
}

function loadExample(text) {
  typeset.checked = true;
  formula.value = text;
  formula.setSelectionRange(text.length, text.length);
  formula.focus({ preventScroll: true });
  updateMirror();
  editor.scrollIntoView({ block: 'nearest' });
}

formula.addEventListener('input', updateMirror);
reset.addEventListener('click', () => loadExample(formula.defaultValue));
updateMirror();
reset.hidden = false;
mirror.parentElement.hidden = false;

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
