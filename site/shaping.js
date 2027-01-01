// A few shapers stop processing a dense equation before they reach the
// positioning lookups. Supplying extra zero-width characters increases
// their per-run budget. Only do this when a known matrix needs it.
window.TypFontPreview = {
  padding(family = 'TypFont') {
    const probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:100px TypFont';
    probe.style.fontFamily = family;
    probe.textContent = '$mat(1,2;3,4)$';
    document.body.append(probe);
    const width = probe.getBoundingClientRect().width;
    const suffix = '\u2060'.repeat(128);
    probe.textContent += suffix;
    const paddedWidth = probe.getBoundingClientRect().width;
    probe.remove();
    return Math.abs(width - paddedWidth) > 1 ? suffix : '';
  }
};

// WPE WebKit can measure a stacked fraction correctly yet draw all three
// parts on a single baseline. Test the ink of a fixed sample, never user text.
function flattensFraction(pen) {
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

// Keep the font in charge of parsing and layout. If the host flattens all
// vertical offsets, use HarfBuzz to position the same OTF outlines in SVG.
function loadPreviewScript(src) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.onload = resolve;
    script.onerror = () => reject(new Error('Preview asset unavailable'));
    document.head.append(script);
  });
}

TypFontPreview.packs = Object.create(null);
async function previewFont(stem) {
  await loadPreviewScript('./' + stem + '-preview.js');
  const bytes = Uint8Array.from(atob(TypFontPreview.packs[stem]), c => c.charCodeAt(0));
  delete TypFontPreview.packs[stem];
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
  return new Response(stream).arrayBuffer();
}

let harfbuzz;
async function vectorPreview(otf) {
  harfbuzz ??= (async () => {
    // The standalone custom builder already contains this module.
    if (!window.TypFontLoadHarfBuzz) await loadPreviewScript('./harfbuzz.js');
    return window.TypFontLoadHarfBuzz();
  })();
  const [hb, bytes] = await Promise.all([harfbuzz, otf]);
  const face = new hb.Face(new hb.Blob(bytes));
  const font = new hb.Font(face);
  const cache = new Map();
  const em = units => (units / face.upem) + 'em';
  const node = tag => document.createElementNS('http://www.w3.org/2000/svg', tag);

  function shape(text) {
    const buf = new hb.Buffer();
    buf.addText(text);
    buf.guessSegmentProperties();
    hb.shape(font, buf);
    return buf.getGlyphInfosAndPositions();
  }

  // Check the second shaper independently before offering a rendered view.
  const probe = shape('$a/b$');
  if (!probe.some(g => g.yOffset > 0) || !probe.some(g => g.yOffset < 0)) {
    throw Error('No stacked fraction');
  }

  function line(text) {
    const svg = node('svg');
    let x = 0, top = .8 * face.upem, bottom = -.2 * face.upem;
    for (const g of shape(text)) {
      const id = g.codepoint;
      if (!id) throw Error('Missing character');
      if (!cache.has(id)) cache.set(id, { d: font.glyphToPath(id), extents: font.glyphExtents(id) });
      const { d, extents } = cache.get(id);
      if (d) {
        const path = node('path');
        path.setAttribute('transform', 'translate(' + (x + g.xOffset) + ' ' + -g.yOffset + ') scale(1 -1)');
        path.setAttribute('d', d);
        svg.append(path);
        if (extents) {
          const y = g.yOffset + extents.yBearing;
          top = Math.max(top, y);
          bottom = Math.min(bottom, y + extents.height);
        }
      }
      x += g.xAdvance;
    }
    const height = top - bottom + .2 * face.upem;
    const width = Math.max(1, x);
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('viewBox', [0, -top - .1 * face.upem, width, height].join(' '));
    Object.assign(svg.style, {
      display: 'block', overflow: 'visible', fill: 'currentColor', stroke: 'none',
      width: em(width), height: em(height)
    });
    const row = document.createElement('i');
    Object.assign(row.style, {
      display: 'flex', alignItems: 'center', marginInline: 'auto',
      overflow: 'visible', minHeight: '1lh', width: em(width)
    });
    row.append(svg);
    return { row, height };
  }

  return (target, text) => {
    try {
      // Limit the number of SVG paths from pasted input or a shared link.
      const lines = text.split('\n');
      if (text.length > 4096 || lines.length > 128) throw Error('Long input');
      const source = document.createElement('samp');
      source.style.cssText = 'position:absolute;overflow:hidden;width:1px;height:1px;clip-path:inset(50%);white-space:pre;font-family:monospace';
      source.textContent = text;
      const rows = lines.map(line);
      const height = Math.max(...rows.map(r => r.height));
      target.style.setProperty('--ink-height', em(height));
      target.replaceChildren(source, ...rows.map(r => r.row));
    } catch {
      // Unsupported glyphs and oversized previews should remain legible.
      const code = document.createElement('samp');
      code.textContent = text;
      target.replaceChildren(code);
    }
  };
}
