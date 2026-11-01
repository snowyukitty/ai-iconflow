// Home page only: the hero's size rail and its one-time resolve.
{
  const label = (element, name, fallback) => element?.dataset?.[name] || fallback;

  const scrub = document.querySelector('[data-hero-scrub]');
  if (scrub) {
    const icon = document.querySelector('.hero-icon');
    const wrap = icon.closest('.hero-icon-wrap');
    const sizeLabel = document.querySelector('[data-hero-size]');
    const loupe = document.querySelector('[data-hero-loupe]');
    const zoom = document.querySelector('[data-hero-zoom]');
    const actual = document.querySelector('[data-hero-actual]');
    const sizes = [16, 24, 32, 48, 64, 128];
    const proofs = sizes.map((size) => {
      const proof = new Image();
      proof.src = `/assets/proof/icon-${size}.png?v=petal`;
      return proof.decode();
    });
    const show = () => {
      const index = Number(scrub.value);
      const native = index < sizes.length;
      const size = sizes[index];
      if (native) {
        const source = `/assets/proof/icon-${size}.png?v=petal`;
        zoom.src = source;
        actual.src = source;
        actual.width = size;
        actual.height = size;
      }
      icon.hidden = native;
      loupe.hidden = !native;
      wrap.classList.toggle('is-native', native);
      sizeLabel.textContent = native
        ? label(sizeLabel, 'labelNative', 'native {size} × {size} px · exact pixels').replaceAll('{size}', String(size))
        : label(sizeLabel, 'labelGate', 'review gate passed · 6/6');
      scrub.setAttribute(
        'aria-valuetext',
        native ? label(scrub, 'labelPixels', '{size} pixels').replaceAll('{size}', String(size))
               : label(scrub, 'labelVector', 'vector source'),
      );
    };

    // The first thing the page does is what the product does: the real 16px
    // proof, then every real rung, then the source. It runs once, only when every
    // proof has decoded, never under reduced motion, and any touch of the rail
    // ends it. Without it the hero simply starts at the vector.
    let intro = 0;
    const stopIntro = () => { clearTimeout(intro); intro = -1; sizeLabel.setAttribute('aria-live', 'polite'); };
    scrub.addEventListener('input', () => { stopIntro(); show(); });
    scrub.addEventListener('pointerdown', stopIntro);
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      Promise.all(proofs).then(() => {
        if (intro === -1) return;
        // Seven size announcements on arrival would be noise; only a visitor's
        // own drag is worth saying aloud.
        sizeLabel.setAttribute('aria-live', 'off');
        const step = (index) => {
          if (intro === -1) return;
          if (index === sizes.length) sizeLabel.setAttribute('aria-live', 'polite');
          scrub.value = String(index);
          show();
          if (index < sizes.length) intro = setTimeout(step, index === 0 ? 700 : 170, index + 1);
        };
        step(0);
      }).catch(() => {});
    }
  }
}
