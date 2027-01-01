// The visitor presses the shutter. The photographer has until the count of 16
// to make it into the picture. Every frame on the print is a real native file.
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
  const photographer = find('photographer');
  const whale = studio.querySelector('#s-whale-breach');
  const dog = studio.querySelector('#s-corgi-bound');
  const splash = studio.querySelector('#s-splash');
  const drop = studio.querySelector('#s-drop');
  const actions = find('sheet-actions');
  const save = find('save-proof');
  const source = find('open-art');
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const wait = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });
  const spring = 'cubic-bezier(.3,1.5,.5,1)';
  const prompt = note.textContent;
  let busy = false;

  const hop = (sitter, height = 16, options = {}) => {
    if (calm.matches) return;
    sitter.firstElementChild.animate([
      { transform: 'none' },
      { transform: 'translateY(-' + height + '%) rotate(-3deg)', offset: .44 },
      { transform: 'none' },
    ], { duration: 420, easing: 'ease-in-out', ...options });
  };

  // The camera and the empty seat are on different planes. Find both in this
  // viewport and plot the photographer's jumps along the line between them.
  const joinClass = () => {
    const start = photographer.getBoundingClientRect();
    stage.classList.add('is-shot');
    if (calm.matches) return;
    const end = photographer.getBoundingClientRect();
    const dx = start.x - end.x + (start.width - end.width) / 2;
    const dy = start.y - end.y + (start.height - end.height) / 2;
    const fromFloor = start.y > end.y;
    const frames = [];
    // Cross above the dog on the way down from the camera. On the phone
    // the camera is below the cast, so a single shorter jump reaches the seat.
    for (let step = 0; step <= 32; step += 1) {
      const t = Math.min(1, step / 24);
      const u = step <= 24 ? t : (step - 24) / 8;
      const reach = step > 24 ? .17 : fromFloor ? .63 : 2.17;
      const lift = end.height * reach * 4 * u * (1 - u);
      const ratio = 1 + (start.width / end.width - 1) * (1 - t);
      frames.push({
        translate: `${dx * (1 - t) ** 1.35}px ${dy * (1 - t) - lift}px`,
        transform: `scale(${ratio})`,
      });
    }
    photographer.animate(frames, { duration: 1500, easing: 'linear' });
  };

  const takePhoto = async () => {
    if (busy) return;
    busy = true;
    shutter.setAttribute('aria-disabled', 'true');
    sheet.classList.add('is-away');
    sheet.inert = true;
    sheet.hidden = false;
    // Every exposure starts fresh. Keep the tab that the visitor chose.
    sheet.querySelectorAll('.face').forEach((item) => item.setAttribute('aria-pressed', 'false'));
    sitters.forEach((item) => item.classList.remove('is-called'));
    actions.hidden = caller.hidden = true;
    note.textContent = prompt;
    status.textContent = '';
    if (stage.classList.contains('is-shot')) hop(photographer, 32);
    else joinClass();
    if (!calm.matches) {
      countdown.hidden = false;
      shutter.classList.add('is-counting');
      for (const size of [64, 32, 16]) {
        countdown.textContent = size;
        countdown.animate([{ transform: 'scale(1.22)' }, { transform: 'none' }], { duration: 230, easing: spring });
        if (size === 32) {
          whale.firstElementChild.animate([
            { transform: 'none' },
            { transform: 'translate(5%, 4%) scale(.91)' },
            { transform: 'translate(-3%, -1%) rotate(-3deg) scale(1.02)' },
            { transform: 'none' },
          ], { duration: 830, easing: 'ease-in-out' });
        }
        if (size === 16) {
          splash.animate([{ transform: 'translate(45%, 20%) scale(.2)' }, { transform: 'none' }], { duration: 400, easing: spring });
          drop.animate([{ translate: '0 -80%' }, { translate: '0 0' }], { duration: 390, easing: 'ease-in' });
          hop(dog, 19, { duration: 600 });
        }
        await wait(size === 16 ? 412 : 590);
      }
      flash.animate([{ opacity: .78 }, { opacity: 0 }], { duration: 370, easing: 'ease-out' });
      await wait(345);
      countdown.hidden = true;
      shutter.classList.remove('is-counting');
    }
    printPhoto();
    // Below the camera on small screens, the print needs a little more room.
    const room = restingPlace().bottom - innerHeight + 16;
    if (room > 0 && shutter.getBoundingClientRect().bottom > 0) {
      window.scrollBy({ top: room, behavior: calm.matches ? 'instant' : 'smooth' });
    }
  };

  const printPhoto = () => {
    studio.classList.add('has-print');
    void sheet.offsetWidth;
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

  // The paper or the camera may cover the chosen mark.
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

  const answer = (id, animate = true) => {
    const face = [...sheet.querySelectorAll('[data-face]')].find(item => item.dataset.face === id);
    const sitter = sitters.find((item) => item.dataset.sitter === id);
    if (!face || !sitter) return;
    sheet.querySelectorAll('.face').forEach((item) => item.setAttribute('aria-pressed', String(item === face)));
    sitters.forEach((item) => item.classList.toggle('is-called', item === sitter));
    if (animate) hop(sitter, sitter === whale ? 4 : 23, { duration: 480 });
    caller.src = sitter.firstElementChild.getAttribute('src');
    actions.hidden = false;
    caller.hidden = !isCovered(sitter);
    caller.dataset.side = roomiestSide();
    if (animate && !caller.hidden && !calm.matches) {
      caller.animate([{ transform: { above: 'translateY(70%)', below: 'translateY(-70%)', beside: 'translateX(-70%)' }[caller.dataset.side] }, { transform: 'none' }], { duration: 420, easing: spring });
    }
    const pixels = face.firstElementChild.getAttribute('src');
    wear(face.dataset.vector, pixels);
    source.href = face.dataset.vector;
    save.href = pixels;
    save.download = id + '-16.png';
    const tab = window.matchMedia('(hover: hover) and (min-width: 761px)').matches;
    note.textContent = (tab ? note.dataset.labelTab : note.dataset.labelHeard).replace('{name}', face.getAttribute('aria-label'));
    status.textContent = note.textContent;
    if (restingPlace().bottom > innerHeight && sheet.contains(document.activeElement)) {
      sheet.scrollIntoView({ block: 'nearest', behavior: 'instant' });
    }
  };

  languageMenu.addEventListener('langswitch', ({ detail }) => {
    if (!busy && studio.classList.contains('has-print')) {
      detail.print = sheet.querySelector('[aria-pressed="true"]')?.dataset.face || '';
    }
  });
  if (languageVisit?.print != null) {
    stage.classList.add('is-shot');
    sheet.hidden = false;
    printPhoto();
    if (languageVisit.print) answer(languageVisit.print, false);
  }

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
    else hop(sitter, sitter === whale ? 5 : 22);
  });
})();

// Retakes: a press swaps the December drawing with the first sitting.
document.querySelectorAll('[data-retake]').forEach((button) => button.addEventListener('click', () => {
  button.setAttribute('aria-pressed', String(button.getAttribute('aria-pressed') !== 'true'));
}));
