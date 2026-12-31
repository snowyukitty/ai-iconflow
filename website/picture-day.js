// Picture day. The visitor presses the shutter; the countdown runs in icon sizes;
// the photographer has to run to get into its own photo; and the proof sheet
// shows every mark as its real 16px file. A face pressed on the sheet is
// answered by the big one, which then lives in this page's tab until reload.
(() => {
  const studio = document.querySelector('[data-studio]');
  if (!studio) return;
  const find = (name) => studio.querySelector(`[data-${name}]`);
  const stage = find('stage');
  const shutter = find('shutter');
  const countdown = find('countdown');
  const flash = find('flash');
  const sheet = find('sheet');
  const note = find('sheet-note');
  const caller = find('sheet-caller');
  const status = find('studio-status');
  const sitters = [...studio.querySelectorAll('[data-sitter]')];
  const latecomers = ['photographer', 'shy', 'late'].map(find);
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const wait = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });
  const spring = 'cubic-bezier(.3,1.5,.5,1)';
  let busy = false;

  const hop = (sitter, height = 16, options = {}) => {
    if (calm.matches) return null;
    return sitter.firstElementChild.animate([
      { transform: 'none' },
      { transform: 'scale(1.07,.9)', offset: .18 },
      { transform: `translateY(${-height}%) scale(.96,1.05)`, offset: .52 },
      { transform: 'scale(1.06,.93)', offset: .82 },
      { transform: 'none' },
    ], { duration: 460, easing: 'ease-out', ...options });
  };

  // Move somebody from where they are to where .is-shot puts them.
  const travel = (sitter, before, { hops, duration, delay = 0 }) => {
    const now = sitter.getBoundingClientRect();
    if (calm.matches || !now.width) return;
    const dx = before.left - now.left;
    const dy = before.top - now.top;
    const frames = [];
    for (let i = 0; i <= hops * 2; i += 1) {
      const t = i / (hops * 2);
      const lift = i % 2 ? now.height * .3 : 0;
      const lean = hops > 1 && i % 2 ? -7 : 0;
      frames.push({ transform: `translate(${dx * (1 - t)}px, ${dy * (1 - t) - lift}px) rotate(${lean}deg)` });
    }
    sitter.animate(frames, { duration, delay, fill: 'backwards', easing: 'linear' });
  };

  // They were told to stand still. A few of them manage it.
  const fidget = async () => {
    for (let i = 0; i < 6 && !busy && !calm.matches; i += 1) {
      hop(sitters[Math.floor(Math.random() * sitters.length)], 7);
      await wait(640);
    }
  };

  const takePhoto = async () => {
    if (busy) return;
    busy = true;
    shutter.setAttribute('aria-disabled', 'true');   // not disabled: that would drop the keyboard's place
    const first = !stage.classList.contains('is-shot');
    sheet.classList.add('is-away');
    sheet.inert = true;                     // gone means gone for the keyboard too
    sheet.hidden = false;                   // take the room now, not while somebody reads what is below
    if (!first) {
      // Nobody ever holds the same pose twice.
      sitters.forEach((sitter) => sitter.classList.toggle('is-turned', Math.random() < .28));
    }
    if (!calm.matches) {
      if (first) {
        const from = latecomers.map((sitter) => sitter.getBoundingClientRect());
        stage.classList.add('is-shot');
        const [photographer, shy, late] = latecomers;
        travel(photographer, from[0], { hops: 6, duration: 1750, delay: 120 });
        travel(shy, from[1], { hops: 3, duration: 1200, delay: 620 });
        travel(late, from[2], { hops: .5, duration: 1900 });
      }
      countdown.hidden = false;
      shutter.classList.add('is-counting');
      for (const size of [64, 32, 16]) {
        countdown.textContent = size;
        countdown.animate([{ transform: 'scale(1.35)' }, { transform: 'none' }], { duration: 260, easing: spring });
        await wait(size === 16 ? 480 : 700);
      }
      flash.animate([{ opacity: .94 }, { opacity: 0 }], { duration: 620, easing: 'ease-out' });
      sitters.forEach((sitter) => hop(sitter, 12 + Math.random() * 22, { delay: Math.random() * 90 }));
      await wait(560);
      countdown.hidden = true;
      shutter.classList.remove('is-counting');
    }
    stage.classList.add('is-shot');
    void sheet.offsetWidth;                 // let the entrance start from the camera
    sheet.classList.remove('is-away');
    sheet.inert = false;
    status.textContent = status.dataset.labelDone;
    shutter.textContent = shutter.dataset.labelAgain;
    shutter.removeAttribute('aria-disabled');
    busy = false;
  };

  const wear = (vector, pixels) => {
    document.querySelectorAll('link[rel="icon"]').forEach((link) => link.remove());
    const link = document.createElement('link');
    link.rel = 'icon';
    link.type = 'image/svg+xml';
    link.href = vector;
    document.head.append(link);
    document.querySelectorAll('[data-wears]').forEach((image) => {
      image.src = image.dataset.wears === '16' ? pixels : vector;
    });
  };

  // Layout position, so a transform still running does not count.
  const restingPlace = () => {
    const parent = sheet.offsetParent.getBoundingClientRect();
    const left = parent.left + sheet.offsetLeft;
    const top = parent.top + sheet.offsetTop;
    return { left, top, right: left + sheet.offsetWidth, bottom: top + sheet.offsetHeight };
  };

  // The paper lies over some of the front rows and the camera over others.
  const isCovered = (sitter) => {
    const box = sitter.getBoundingClientRect();
    const middle = box.top + box.height * .4;
    if (!box.width || middle < 90 || middle > innerHeight) return true;
    return [restingPlace(), find('camera').getBoundingClientRect()].some((over) => {
      const across = Math.min(box.right, over.right) - Math.max(box.left, over.left);
      const down = Math.min(box.bottom, over.bottom) - Math.max(box.top, over.top);
      return across > 0 && down > 0 && across * down > box.width * box.height * .3;
    });
  };

  // Lean out where there is window to be seen in; the header takes the top 90px.
  const roomiestSide = () => {
    const paper = restingPlace();
    const above = paper.top - 90;
    const below = innerHeight - paper.bottom;
    if (above >= 90) return 'above';
    if (below >= 90) return 'below';
    if (document.documentElement.clientWidth - paper.right >= 90) return 'beside';
    return above > below ? 'above' : 'below';
  };

  const answer = (id) => {
    const face = sheet.querySelector(`[data-face="${id}"]`);
    const sitter = sitters.find((item) => item.dataset.sitter === id);
    if (!face || !sitter) return;
    sheet.querySelectorAll('.face').forEach((item) => item.setAttribute('aria-pressed', String(item === face)));
    sitters.forEach((item) => item.classList.toggle('is-called', item === sitter));
    hop(sitter, 34, { iterations: 2, duration: 520 });
    caller.src = sitter.firstElementChild.getAttribute('src');
    caller.hidden = !isCovered(sitter);
    caller.dataset.side = roomiestSide();
    if (!caller.hidden && !calm.matches) {
      caller.animate([{ transform: { above: 'translateY(70%)', below: 'translateY(-70%)', beside: 'translateX(-70%)' }[caller.dataset.side] }, { transform: 'none' }], { duration: 420, easing: spring });
    }
    const pixels = face.firstElementChild.getAttribute('src');
    wear(pixels.replace('-16.png', '.svg'), pixels);
    const tab = window.matchMedia('(hover: hover) and (min-width: 761px)').matches;
    note.textContent = (tab ? note.dataset.labelTab : note.dataset.labelHeard).replace('{name}', face.getAttribute('aria-label'));
    status.textContent = note.textContent;
  };

  shutter.addEventListener('click', takePhoto);
  sheet.addEventListener('click', (event) => {
    const face = event.target.closest('[data-face]');
    if (face) answer(face.dataset.face);
  });
  // The big ones answer as well, once there is a sheet to answer from.
  stage.addEventListener('click', (event) => {
    const sitter = event.target.closest('[data-sitter]');
    if (!sitter || busy) return;
    if (stage.classList.contains('is-shot')) answer(sitter.dataset.sitter);
    else hop(sitter, 24);
  });
  setTimeout(fidget, 900);
})();

// Retakes: a press swaps the December drawing with the first sitting.
document.querySelectorAll('[data-retake]').forEach((button) => button.addEventListener('click', () => {
  button.setAttribute('aria-pressed', String(button.getAttribute('aria-pressed') !== 'true'));
}));
