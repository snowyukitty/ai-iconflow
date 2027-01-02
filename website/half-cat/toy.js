// The seam is the control. Everything left of it is crayon, everything right of it is pixels.
// Cross the nose and the cat sneezes. The tab icon is the same cat at 16px, so it sneezes too.
(() => {
  const toy = document.querySelector('[data-toy]');
  if (!toy) return;
  const find = (name) => toy.querySelector(`[data-${name}]`);
  const [stage, mini, seamButton, say] = ['stage', 'mini', 'seam', 'say'].map(find);
  const c = stage.getContext('2d');
  const tab = mini.getContext('2d');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // cells:start
  const ROWS = [".....hs.", "....hos.", "...hpps.", "dhhopps.", "doodoos.", "doodooos", "ooooooos", "ooowkoos", "oookkoos", "oookkoos", "kmooooos", "mmkoooos", "tkooooos", "toooos..", "sssss...", "........"];
  // cells:end
  const INK = '#1A1F4D';
  const COOL = { o: '#2F5FE8', h: '#5C8CFF', s: '#2650CC', p: '#FF9DB8', d: '#1C3FB5', k: INK, w: '#FFFFFF', m: '#FFF3E0', t: '#FF3D6E' };
  const WARM = { ...COOL, o: '#FF8420', h: '#FF8420', s: '#FF8420', d: '#DB5A00' };
  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
  const any = (low, high) => low + Math.random() * (high - low);

  const frames = [0, 1, 2].map((index) => {
    const image = new Image();
    image.src = `/half-cat/crayon-${index}.svg?v=1`;
    return image;
  });

  // One favicon, drawn here, in place of the files the page arrived with.
  const favicon = document.createElement('link');
  favicon.rel = 'icon';
  let ownsFavicon = false;

  // The left side mirrors the right, except for the light in the eye.
  const tiles = [];
  for (let y = 0; y < 16; y += 1) {
    for (let x = 0; x < 16; x += 1) {
      let key = ROWS[y][x < 8 ? 7 - x : x - 8];
      if (key === '.') continue;
      if (x < 8 && y === 7 && 'wk'.includes(key)) key = x === 3 ? 'w' : 'k';
      tiles.push({ x, y, key, px: 0, py: 0, vx: 0, vy: 0, turn: 0, spin: 0, on: false, size: 0, free: false, back: 0 });
    }
  }
  // An empty cell belongs to its nearest tile, so the drawing's edge shows when that tile leaves.
  const rim = [];
  for (let y = 0; y < 16; y += 1) {
    for (let x = 0; x < 16; x += 1) {
      if (tiles.some((p) => p.x === x && p.y === y)) continue;
      rim.push({ x, y, of: tiles.reduce((a, p) => (Math.hypot(p.x - x, p.y - y) < Math.hypot(a.x - x, a.y - y) ? p : a)) });
    }
  }
  const away = (p) => p.on && (Math.abs(p.px) + Math.abs(p.py) > 26 || p.size < 0.6);

  let width; let height; let scale; let left; let top; let floor; let density;
  let seam = 1024; let aim = 1024; let grip = null;
  let time = 0; let last = 0; let tilt = 0; let tiltSpeed = 0; let squeeze = 0;
  let sneezeAt = 0; let armed = true; let tickle = 0; let shiver = 0; let touched = false;
  let late = null; let crumbs = []; let iconAt = 0; let iconKey = ''; let speech = 0;
  const pointer = { x: 512, y: 300, vx: 0, inside: false };

  const measure = () => {
    density = Math.min(2, window.devicePixelRatio || 1);
    width = toy.clientWidth;
    height = toy.clientHeight;
    const shelf = find('shelf').offsetHeight;
    const title = say.offsetTop + say.offsetHeight;
    floor = height - shelf;
    // The crayon stands 90 units above the ears.
    scale = Math.min(width * 0.9, (floor - title - 12) * 0.97, 760) / 1024;
    left = (width - 1024 * scale) / 2;
    top = floor - 950 * scale;
    stage.width = width * density;
    stage.height = height * density;
    follow();
  };
  const follow = () => {
    seamButton.style.left = `${left + seam * scale - 32}px`;
    seamButton.style.top = `${top + 40 * scale - 90}px`;
  };
  const inCat = (event) => {
    const box = toy.getBoundingClientRect();
    return { x: (event.clientX - box.left - left) / scale, y: (event.clientY - box.top - top) / scale };
  };
  const speak = (name) => { say.textContent = say.dataset[name]; };

  const sneeze = () => {
    if (sneezeAt) return;
    sneezeAt = time + 0.42;
    armed = false;
  };
  const blow = () => {
    clearTimeout(speech);
    speak('labelAchoo');
    speech = setTimeout(() => speak('labelBless'), 1500);
    if (calm) return;
    tiltSpeed -= 9;
    const here = tiles.filter((p) => p.on);
    for (const p of here) {
      const near = 1 - Math.min(1, Math.hypot(p.x - 7.5, p.y - 11) / 13);
      p.free = true;
      p.back = time + 1.15 + (15 - p.y) * 0.045 + any(0, 0.25);
      p.vx = any(420, 1320) * (0.5 + near) * (p.x < 7 ? -0.7 : 1);
      p.vy = -any(380, 1280);
      p.spin = any(-8, 8);
    }
    // One pixel is always late. Tap it and it remembers.
    const plain = here.filter((p) => p.y > 3 && p.y < 7 && p.x > 9 && p.x < 14 && 'os'.includes(p.key));
    late = plain.length ? plain[Math.floor(Math.random() * plain.length)] : null;
    if (late) { late.back = time + 5.2; late.vx = Math.max(late.vx, 1100); }
    for (let index = 0; index < 16; index += 1) {
      crumbs.push({ x: 470, y: 740, vx: -any(300, 1200), vy: any(-700, 200), turn: any(0, 6), long: any(30, 80),
        colour: ['#FF8420', '#FFAE52', '#F2690A', '#FF3D6E'][index % 4], life: 1 });
    }
  };
  const poke = (x, y, force) => {
    if (late?.free && time < late.back && Math.hypot(late.x * 64 + 32 + late.px - x, late.y * 64 + 32 + late.py - y) < 120) late.back = time;
    if (x < seam) {
      if (y > 150 && y < 960) tickle = Math.min(1, tickle + 0.12 * force);
      return;
    }
    if (calm) return;
    for (const p of tiles) {
      if (!p.on || p.free) continue;
      const dx = p.x * 64 + 32 + p.px - x;
      const dy = p.y * 64 + 32 + p.py - y;
      const distance = Math.hypot(dx, dy);
      if (distance > 170) continue;
      const near = 1 - distance / 170;
      p.vx += (dx / (distance + 20)) * near * 900 * force + pointer.vx * 0.25 * near;
      p.vy += (dy / (distance + 20)) * near * 900 * force;
      p.spin += any(-3, 3) * force;
    }
  };

  toy.addEventListener('pointermove', (event) => {
    const at = inCat(event);
    const travel = Math.hypot(at.x - pointer.x, at.y - pointer.y);
    pointer.vx = clamp((at.x - pointer.x) * 30, -2400, 2400);
    Object.assign(pointer, { x: at.x, y: at.y, inside: true });
    if (grip !== null) aim = clamp(at.x - grip, 0, 1024);
    else poke(at.x, at.y, Math.min(1, travel / 50) * 0.8);
  });
  toy.addEventListener('pointerleave', () => { pointer.inside = false; });
  const press = (event) => {
    const at = inCat(event);
    touched = true;
    const onCrayon = event.currentTarget === seamButton || Math.abs(at.x - seam) < 34;
    if (onCrayon) {
      grip = at.x - seam;
      event.currentTarget.setPointerCapture(event.pointerId);
    } else if (Math.hypot(at.x - 512, at.y - 690) < 110) sneeze();
    else poke(at.x, at.y, 1.7);
  };
  for (const target of [stage, seamButton]) {
    target.addEventListener('pointerdown', press);
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture']) target.addEventListener(end, () => { grip = null; });
  }
  seamButton.addEventListener('keydown', (event) => {
    const step = { ArrowLeft: -64, ArrowDown: -64, ArrowRight: 64, ArrowUp: 64 }[event.key];
    if (step) aim = clamp(Math.round(aim / 64) * 64 + step, 0, 1024);
    else if (event.key === 'Home') aim = 0;
    else if (event.key === 'End') aim = 1024;
    else if (event.key === 'Enter' || event.key === ' ') sneeze();
    else return;
    touched = true;
    event.preventDefault();
  });

  const eye = (x, y, side, shut, look) => {
    c.strokeStyle = INK; c.fillStyle = INK; c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = 36;
    c.beginPath();
    if (shut === 'tight') {
      c.moveTo(x - 62 * side, y - 46); c.lineTo(x + 54 * side, y + 8); c.lineTo(x - 62 * side, y + 56); c.stroke();
    } else if (shut) {
      c.moveTo(x - 88, y + 44); c.bezierCurveTo(x - 68, y - 66, x + 68, y - 70, x + 90, y + 46); c.stroke();
    } else {
      c.ellipse(x, y, 70, 92, 0, 0, 7); c.fill();
      c.fillStyle = '#FFF'; c.beginPath(); c.arc(x + look.x * 30, y - 26 + look.y * 34, 28, 0, 7); c.fill();
    }
  };
  const drawCrayon = (x, y, lean) => {
    const box = (a, b, w, h, colour) => { c.fillStyle = colour; c.fillRect(a, b, w, h); };
    c.save(); c.translate(x, y); c.rotate(lean); c.lineJoin = 'round';
    c.beginPath(); c.moveTo(0, 0); c.lineTo(-34, -62); c.lineTo(-34, -250); c.lineTo(34, -250); c.lineTo(34, -62); c.closePath();
    c.fillStyle = '#FF8420'; c.fill();
    box(-34, -216, 34, 120, '#FFF3E0'); box(0, -256, 38, 64, '#2F5FE8'); box(0, -192, 38, 64, '#5C8CFF'); box(0, -128, 38, 66, '#2F5FE8');
    c.strokeStyle = INK; c.lineWidth = 14;
    c.beginPath(); c.moveTo(0, -62); c.lineTo(0, -250); c.lineTo(-34, -250); c.lineTo(-34, -62); c.lineTo(0, 0); c.lineTo(34, -62); c.stroke();
    c.restore();
  };

  const drawTab = () => {
    const edge = Math.round(seam / 64);
    const wink = Math.abs(seam - 512) < 100;
    let key = `${edge}|${wink}`;
    tab.clearRect(0, 0, 16, 16);
    for (const p of tiles) {
      const warm = p.x < edge;
      let colour = (warm ? WARM : COOL)[p.key];
      if (warm && wink && p.x < 8 && p.y > 6 && p.y < 10 && 'kw'.includes(p.key)) colour = p.y === 7 ? INK : WARM.o;
      if (warm && wink && p.y === 8 && (p.x === 2 || p.x === 5)) colour = INK;
      const x = p.x + (p.on ? Math.round(p.px / 64) : 0);
      const y = p.y + (p.on ? Math.round(p.py / 64) : 0);
      if (x !== p.x || y !== p.y) key += `${p.x},${x},${y};`;
      tab.fillStyle = colour;
      tab.fillRect(x, y, 1, 1);
    }
    if (key === iconKey || time < iconAt) return;
    iconKey = key;
    iconAt = time + 0.18;
    if (!touched) return; // the page keeps its own icon until someone plays
    favicon.href = mini.toDataURL();
    if (!ownsFavicon) {
      document.querySelectorAll('link[rel="icon"]').forEach((link) => link.remove());
      document.head.append(favicon);
      ownsFavicon = true;
    }
  };

  const move = (step) => {
    if (!touched && !calm && time > 0.25 && aim === 1024) aim = 512;
    const before = seam;
    seam += (aim - seam) * (calm ? 1 : 1 - Math.exp(-step * (grip === null ? 7 : 30)));
    if (Math.abs(aim - seam) < 0.5) seam = aim;
    if (Math.abs(seam - 512) > 150) armed = true;
    if (armed && before !== seam && ((before - 512) * (seam - 512) <= 0 || Math.abs(seam - 512) < 14)) sneeze();
    squeeze = sneezeAt ? Math.min(1, squeeze + step * 5) : Math.max(0, squeeze - step * 3);
    if (sneezeAt && time > sneezeAt) { sneezeAt = 0; squeeze = calm ? 0 : 1.6; blow(); }
    tiltSpeed += (-tilt * 130 + (sneezeAt && !calm ? 14 : 0) - tiltSpeed * 9) * step;
    tilt += tiltSpeed * step;
    tickle = Math.max(0, tickle - step * 0.9);
    shiver += step * (calm ? 0 : 4 + tickle * 16);
    for (const p of tiles) {
      const on = p.x * 64 + 32 > seam;
      if (on !== p.on) {
        p.on = on;
        if (on) { p.size = 0; if (!calm) { p.py = -any(60, 150); p.spin = any(-4, 4); } } else { p.free = false; if (p === late) late = null; }
      }
      p.size += ((p.on ? 1 : 0) - p.size) * (calm ? 1 : 1 - Math.exp(-step * 18));
      if (p.free && time < p.back) {
        p.vy += 3600 * step; p.px += p.vx * step; p.py += p.vy * step; p.turn += p.spin * step;
        const ground = (15 - p.y) * 64 - 78 + (p.x % 3) * 8;
        if (p.py > ground) { p.py = ground; p.vy *= -0.38; p.vx *= 0.7; p.spin *= 0.5; }
        const west = -left / scale - p.x * 64;
        const east = (width - left) / scale - p.x * 64 - 64;
        if (p.px < west) { p.px = west; p.vx *= -0.6; }
        if (p.px > east) { p.px = east; p.vx *= p === late ? 0 : -0.6; }
      } else {
        if (p === late && p.free) { late = null; speak('labelHome'); }
        p.free = false;
        p.vx += (-p.px * 150 - p.vx * 15) * step; p.vy += (-p.py * 150 - p.vy * 15) * step;
        p.spin += (-p.turn * 150 - p.spin * 15) * step;
        p.px += p.vx * step; p.py += p.vy * step; p.turn += p.spin * step;
      }
    }
    crumbs = crumbs.filter((crumb) => crumb.life > 0);
    for (const crumb of crumbs) {
      crumb.vy += 2600 * step; crumb.x += crumb.vx * step; crumb.y += crumb.vy * step; crumb.turn += step * 6; crumb.life -= step * 0.9;
    }
    return seam - before;
  };

  const draw = (travel) => {
    c.setTransform(density, 0, 0, density, 0, 0);
    c.clearRect(0, 0, width, height);
    c.fillStyle = '#FFE49A'; c.beginPath(); c.arc(width / 2, floor, Math.min(width * 0.62, 760 * scale), Math.PI, 0); c.fill();
    c.translate(left, top); c.scale(scale, scale);
    c.save();
    c.translate(512, 950); c.rotate(tilt * -0.05 + Math.sin(time * 34) * tickle * 0.018);
    c.scale(1 + squeeze * 0.018, 1 - squeeze * 0.03); c.translate(-512, -950);
    // Crayon reaches the first pixel column, and shows wherever a tile is not at home.
    const column = Math.floor((seam - 32) / 64) + 1;
    const edge = column > 15 ? 1100 : column * 64;
    c.save(); c.beginPath(); c.rect(-60, -60, edge + 60, 1100);
    for (const p of tiles) if (p.x * 64 + 64 > seam && away(p)) c.rect(p.x * 64 - 0.5, p.y * 64 - 0.5, 65, 65);
    for (const q of rim) if (q.x * 64 + 64 > seam && away(q.of)) c.rect(q.x * 64 - (q.x ? 0 : 60) - 0.5, q.y * 64 - 0.5, q.x % 15 ? 65 : 125, 65);
    c.clip();
    const sheet = frames[Math.floor(shiver) % 3];
    if (sheet.complete && sheet.naturalWidth) c.drawImage(sheet, 0, 0, 1024, 1024);
    const stray = late?.free && time > late.back - 3.4 && time < late.back ? late : null;
    const settled = grip === null && Math.abs(aim - seam) < 4;
    let target = { x: seam, y: 250 };
    if (stray) target = { x: stray.x * 64 + stray.px, y: stray.y * 64 + stray.py };
    else if (settled) target = pointer.inside ? pointer : { x: 512, y: 250 };
    const look = (x) => { const dx = target.x - x; const dy = target.y - 540; const d = Math.hypot(dx, dy) + 120; return { x: dx / d, y: dy / d }; };
    const tight = squeeze > 0.25 ? 'tight' : false;
    const blink = !calm && time % 4.3 < 0.12;
    eye(256, 548, 1, tight || tickle > 0.25 || (!stray && settled && Math.abs(seam - 512) < 100) || blink, look(256));
    eye(768, 548, -1, tight || tickle > 0.25 || blink, look(768));
    c.restore();
    for (const p of tiles) {
      if (p.size < 0.02) continue;
      const side = (64 + 1.3 / scale) * p.size; // a hair over, so no grid shows between neighbours
      c.save(); c.translate(p.x * 64 + 32 + p.px, p.y * 64 + 32 + p.py); c.rotate(p.turn);
      c.fillStyle = tight && p.key === 'w' ? INK : COOL[p.key];
      c.fillRect(-side / 2, -side / 2, side, side); c.restore();
    }
    c.restore();
    for (const crumb of crumbs) {
      c.save(); c.globalAlpha = Math.min(1, crumb.life * 3); c.translate(crumb.x, crumb.y); c.rotate(crumb.turn);
      c.strokeStyle = crumb.colour; c.lineWidth = 18; c.lineCap = 'round';
      c.beginPath(); c.moveTo(-crumb.long / 2, 0); c.lineTo(crumb.long / 2, 4); c.stroke(); c.restore();
    }
    const nudge = !touched && !calm && time > 3.4 ? Math.sin(time * 5) * 0.1 * Math.max(0, Math.sin(time * 1.1)) : 0;
    const hop = touched || calm ? 0 : Math.abs(Math.sin(time * 3)) * 10;
    drawCrayon(seam, 176 - hop, clamp(travel * 0.012, -0.35, 0.35) + nudge + 0.06);
  };

  // Rest when nobody can see the cat.
  let seen = true; let running = 0;
  const frame = (now) => {
    const step = clamp((now - last) / 1000, 0, 0.033);
    last = now; time += step;
    const travel = move(step);
    draw(travel);
    follow();
    const value = String(Math.round(seam / 64));
    if (seamButton.getAttribute('aria-valuenow') !== value) seamButton.setAttribute('aria-valuenow', value);
    drawTab();
    toy.dataset.out = String(tiles.filter((p) => p.free).length);
    running = seen ? requestAnimationFrame(frame) : 0;
  };
  const wake = () => { if (seen && !running) { last = performance.now(); running = requestAnimationFrame(frame); } };
  new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; wake(); }).observe(toy);

  if (calm) { seam = 512; aim = 512; armed = false; }
  new ResizeObserver(measure).observe(toy);
  document.fonts?.ready.then(measure);
  measure();
  wake();
})();
