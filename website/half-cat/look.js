/* The large print under a glass, and the loop's pause button. */
(() => {
  const sheet = document.querySelector('[data-sheet]');
  const glass = sheet.querySelector('[data-glass]');
  const small = sheet.querySelector('img');
  const lens = glass.firstElementChild;
  const found = document.querySelector('[data-found]');
  const tally = document.querySelector('[data-tally]');
  const home = found.getAttribute('href');
  const met = new Set();
  let map = null; let large = null; let asked = false; let now = null;
  const at = { x: 0, y: 0 };

  const draw = () => {
    if (!map) return;
    const shown = sheet.clientWidth; const wide = glass.offsetWidth;
    glass.style.left = `${at.x / map.size * shown - wide / 2}px`;
    glass.style.top = `${at.y / map.size * shown - wide / 2}px`;
    const c = lens.getContext('2d');
    const picture = large || small;
    const ratio = picture.naturalWidth / map.size;
    // The glass is a little over two cells wide, so the neighbours peep in.
    const reach = map.cell * 2.3;
    c.imageSmoothingEnabled = !large;
    c.fillStyle = '#ffe294'; c.fillRect(0, 0, lens.width, lens.height);
    c.drawImage(picture, (at.x - reach / 2) * ratio, (at.y - reach / 2) * ratio, reach * ratio, reach * ratio, 0, 0, lens.width, lens.height);
  };
  const say = (icon) => {
    if (!icon || icon === now) return;
    now = icon; met.add(icon.id);
    found.textContent = icon.title; found.hidden = false;
    found.href = icon.id === 'half-cat' ? '#main' : `${home}#case-${icon.id}`;
    tally.textContent = tally.dataset.labelTally.replace('{n}', met.size);
  };
  const look = (x, y) => {
    if (!map) return;
    at.x = Math.min(map.size, Math.max(0, x)); at.y = Math.min(map.size, Math.max(0, y));
    draw();
    say(map.icons.find((i) => at.x >= i.x && at.x < i.x + map.cell && at.y >= i.y && at.y < i.y + map.cell));
  };
  const centre = (icon) => look(icon.x + map.cell / 2, icon.y + map.cell / 2);
  const fetchLarge = () => {
    if (large || asked === 'large') return;
    asked = 'large';
    const picture = new Image();
    picture.decoding = 'async'; picture.src = '/half-cat/media/print-4096.webp';
    picture.decode().then(() => { large = picture; draw(); }, () => { asked = true; });
  };
  const open = async () => {
    if (asked) return;
    asked = true;
    try {
      map = await (await fetch('/half-cat/media/print.json')).json();
      await small.decode();
    } catch { map = null; asked = false; return; }
    glass.hidden = false;
    // Start beside the eye, one step away from the cat in it.
    const cat = map.icons.find((i) => i.id === 'half-cat');
    look(cat.x - map.cell * 0.5, cat.y + map.cell * 1.5);
    if (!navigator.connection?.saveData) fetchLarge();
  };

  const point = (event) => {
    if (!map) return;
    fetchLarge();
    const box = sheet.getBoundingClientRect();
    look((event.clientX - box.left) / box.width * map.size, (event.clientY - box.top) / box.height * map.size);
  };
  sheet.addEventListener('pointerdown', (event) => { point(event); if (event.pointerType === 'mouse') event.preventDefault(); glass.focus({ preventScroll: true }); });
  sheet.addEventListener('pointermove', point);
  glass.addEventListener('keydown', (event) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
    if (!step || !map) return;
    event.preventDefault(); fetchLarge();
    // The nearest icon in that direction; sideways distance costs more.
    const from = now || map.icons[0];
    const next = map.icons.map((icon) => {
      const dx = icon.x - from.x; const dy = icon.y - from.y;
      const ahead = dx * step[0] + dy * step[1]; const aside = Math.abs(dx * step[1]) + Math.abs(dy * step[0]);
      return { icon, cost: ahead < map.cell / 2 ? Infinity : ahead + aside * 2.5 };
    }).sort((a, b) => a.cost - b.cost)[0];
    if (next.cost < Infinity) centre(next.icon);
  });
  addEventListener('resize', draw);
  new IntersectionObserver((entries, watcher) => {
    if (entries.some((entry) => entry.isIntersecting)) { watcher.disconnect(); open(); }
  }, { rootMargin: '300px' }).observe(sheet);

  const stage = document.querySelector('[data-loop]');
  const film = stage.querySelector('img');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let playing = false;
  const play = (on) => {
    playing = on;
    film.src = `/half-cat/media/half-cat-loop.svg${on ? '' : '#still'}`;
    stage.classList.toggle('is-still', !on);
    stage.setAttribute('aria-label', on ? stage.dataset.labelPause : stage.dataset.labelPlay);
  };
  play(false);
  if (calm.matches) { stage.disabled = true; stage.classList.remove('is-still'); } else {
    let chosen = false;
    stage.addEventListener('click', () => { chosen = true; play(!playing); });
    new IntersectionObserver((entries) => { if (!chosen) play(entries.at(-1).isIntersecting); }, { threshold: 0.4 }).observe(stage);
  }
})();
