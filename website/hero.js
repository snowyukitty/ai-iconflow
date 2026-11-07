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
      sizeLabel.classList.toggle('is-passed', !native);
      sizeLabel.textContent = native
        ? label(sizeLabel, 'labelNative', 'native {size} × {size} px · exact pixels').replaceAll('{size}', String(size))
        : label(sizeLabel, 'labelGate', 'review gate passed · 6/6');
      scrub.setAttribute(
        'aria-valuetext',
        native ? label(scrub, 'labelPixels', '{size} pixels').replaceAll('{size}', String(size))
               : label(scrub, 'labelVector', 'vector source'),
      );
    };

    sizeLabel.classList.toggle('is-passed', Number(scrub.value) >= sizes.length);

    // The first thing the page does is what the product does, honestly. The
    // mark arrives where a visitor knows it: at its real 16px size in a tab.
    // Then it climbs the ladder with every rung shown at its own native size
    // (never magnified, so never blurry), and at 128 the vector takes over in
    // the same box and opens to full size. It waits until the stage is in
    // view, runs once, never under reduced motion, and any touch of the rail
    // ends it. Without it the hero simply starts at the vector.
    const stage = scrub.closest('.hero-stage');
    const holds = [800, 170, 170, 190, 220, 380];
    let intro = 0;
    let parts = [];
    const settle = () => {
      parts.forEach((part) => part.remove());
      parts = [];
      icon.classList.remove('is-growing', 'is-opening');
      icon.style.removeProperty('--grow-from');
      stage.classList.remove('is-arriving');
    };
    const stopIntro = () => {
      clearTimeout(intro); intro = -1; settle();
      sizeLabel.setAttribute('aria-live', 'polite');
    };
    scrub.addEventListener('input', () => { stopIntro(); show(); });
    scrub.addEventListener('pointerdown', stopIntro);

    const play = () => {
      if (intro === -1) return;
      // Seven size announcements on arrival would be noise; only a visitor's
      // own drag is worth saying aloud.
      sizeLabel.setAttribute('aria-live', 'off');
      const make = (tag, className) => {
        const node = document.createElement(tag);
        node.className = className;
        node.setAttribute('aria-hidden', 'true');
        wrap.append(node);
        parts.push(node);
        return node;
      };
      // A tab silhouette, registered so its favicon sits on the stage centre.
      const tab = make('span', 'hero-tab');
      const grow = make('img', 'hero-grow');
      grow.alt = '';
      grow.classList.add('in-tab');
      const caption = make('span', 'hero-grow-size');
      stage.classList.add('is-arriving');
      icon.classList.add('is-growing');
      const step = (index) => {
        if (intro === -1) return;
        if (index < sizes.length) {
          const size = sizes[index];
          grow.src = `/assets/proof/icon-${size}.png?v=petal`;
          grow.width = size;
          grow.height = size;
          caption.textContent = `${size} px`;
          wrap.style.setProperty('--rung', `${size}px`);
          if (index === 1) { tab.classList.add('is-leaving'); grow.classList.remove('in-tab'); }
          scrub.value = String(index);
          intro = setTimeout(step, holds[index], index + 1);
          return;
        }
        // Hand over to the vector at exactly the last rung's size, then open.
        const from = sizes[sizes.length - 1] / Math.max(1, icon.getBoundingClientRect().width || wrap.clientWidth);
        icon.style.setProperty('--grow-from', String(from));
        parts.forEach((part) => part.remove());
        parts = [];
        icon.classList.replace('is-growing', 'is-opening');
        stage.classList.remove('is-arriving');
        scrub.value = String(sizes.length);
        show();
        intro = setTimeout(() => {
          icon.classList.remove('is-opening');
          icon.style.removeProperty('--grow-from');
          wrap.style.removeProperty('--rung');
          sizeLabel.setAttribute('aria-live', 'polite');
        }, 520);
      };
      step(0);
    };

    if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
      Promise.all(proofs).then(() => {
        if (intro === -1) return;
        const seen = new IntersectionObserver((entries) => {
          if (!entries.some((entry) => entry.isIntersecting)) return;
          seen.disconnect();
          // Let the stage finish settling into view before the mark arrives.
          intro = setTimeout(play, 280);
        }, { threshold: 0.6 });
        seen.observe(stage);
      }).catch(() => {});
    }
  }
}
