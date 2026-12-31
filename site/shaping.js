// A few shapers stop processing a dense equation before they reach the
// positioning lookups. Supplying extra zero-width characters increases
// their per-run budget. Only do this when a known matrix needs it.
window.TypFontPreview = {
  padding() {
    const probe = document.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:100px TypFont';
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
