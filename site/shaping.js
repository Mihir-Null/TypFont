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
