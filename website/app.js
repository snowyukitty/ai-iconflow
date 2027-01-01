document.documentElement.classList.add('js');

const header = document.querySelector('[data-header]');
const menuButton = document.querySelector('[data-menu]');
const nav = document.querySelector('#site-nav');
const languageMenu = document.querySelector('.lang-menu');

const updateHeader = () => header?.classList.toggle('is-scrolled', window.scrollY > 24);
updateHeader();
window.addEventListener('scroll', updateHeader, { passive: true });

const label = (element, name, fallback) => element?.dataset?.[name] || fallback;

const setMenu = (open) => {
  if (open && languageMenu) languageMenu.open = false;
  menuButton.setAttribute('aria-expanded', String(open));
  menuButton.setAttribute(
    'aria-label',
    open ? label(menuButton, 'labelClose', 'Close navigation') : label(menuButton, 'labelOpen', 'Open navigation'),
  );
  nav?.classList.toggle('is-open', open);
};
menuButton?.addEventListener('click', () => setMenu(menuButton.getAttribute('aria-expanded') !== 'true'));
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && menuButton?.getAttribute('aria-expanded') === 'true') { setMenu(false); menuButton.focus({ preventScroll: true }); }
});
document.addEventListener('click', (event) => {
  if (menuButton?.getAttribute('aria-expanded') === 'true' && !event.target.closest('.site-header')) setMenu(false);
});

document.querySelector('.site-header')?.addEventListener('focusout', (event) => {
  if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget) && menuButton) setMenu(false);
});

nav?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => { if (menuButton) setMenu(false); }));

document.querySelectorAll('[data-copy-command]').forEach((copyButton) => {
  copyButton.addEventListener('click', async () => {
    const selector = copyButton.dataset.copyTarget;
    const source = document.querySelector(selector || '[data-install-command]');
    if (!source) return;

    try {
      await navigator.clipboard.writeText(source.textContent.trim());
      copyButton.textContent = label(copyButton, 'labelCopied', 'Copied');
    } catch {
      const range = document.createRange();
      range.selectNodeContents(source);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      copyButton.textContent = label(copyButton, 'labelSelected', 'Selected');
    }
    window.setTimeout(() => { copyButton.textContent = label(copyButton, 'labelCopy', 'Copy'); }, 1600);
  });
});

// Only a language choice hands off a bookmark. History stays native.
const languageVisit = ((menu) => {
  if (!menu) return;
  const key = 'iconflow-reading';
  let visit;
  try {
    const raw = sessionStorage.getItem(key);
    sessionStorage.removeItem(key);
    const saved = JSON.parse(raw);
    if (saved?.url === location.href && Date.now() - saved.time < 30000 &&
        performance.getEntriesByType('navigation')[0]?.type === 'navigate') visit = saved;
  } catch { /* Plain links work without storage. */ }

  const trigger = menu.querySelector('summary');
  const links = [...menu.querySelectorAll('a')];
  const focus = (node) => node.focus({ preventScroll: true });
  const close = () => { menu.open = false; focus(trigger); };
  const keepPlace = () => links.forEach((link) => {
    link.search = location.search;
    link.hash = location.hash;
  });
  keepPlace();
  menu.addEventListener('toggle', () => {
    if (!menu.open) return;
    keepPlace();
    if (menuButton) setMenu(false);
  });
  window.addEventListener('hashchange', keepPlace);
  menu.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && menu.open) return close();
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const index = links.indexOf(event.target);
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    const end = { Home: 0, End: links.length - 1 }[event.key];
    if (!step && (index < 0 || end == null)) return;
    event.preventDefault();
    menu.open = true;
    const next = index < 0 ? links.find(a => a.hasAttribute('aria-current'))
      : links[end ?? (index + step + links.length) % links.length];
    focus(next);
    const list = next.parentElement;
    const y = next.offsetTop;
    list.scrollTop = Math.min(y, Math.max(list.scrollTop, y + next.offsetHeight - list.clientHeight));
  });
  for (const type of ['pointerdown', 'focusin']) document.addEventListener(type, (event) => {
    if (!menu.contains(event.target)) menu.open = false;
  });

  // Match cards by ID and prose by position in the shared template.
  const blocks = () => [...document.querySelectorAll(
    'main :is(h1,h2,h3,p,pre,li,figure,details,article,section,.starter-preview)')];
  const bookmark = () => {
    if (!scrollY) return { y: 0 };
    const line = innerHeight * .4;
    let anchor, next;
    const all = blocks();
    for (const block of all) {
      const box = block.getBoundingClientRect();
      if (!next && box.top > line && box.top < line + 80) next = block;
      if (box.top <= line && box.bottom > line && (!anchor || anchor.contains(block))) anchor = block;
    }
    if (next && (!anchor || anchor.matches('section'))) anchor = next;
    if (!anchor) return { y: scrollY };
    const node = anchor.closest('.gallery-card,.archive-card') || anchor;
    return { id: node.id, index: all.indexOf(node), top: node.getBoundingClientRect().top, y: scrollY };
  };
  links.forEach(link => link.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    keepPlace();
    try {
      localStorage.setItem('iconflow-lang', link.dataset.home);
    } catch {
      if (link.pathname === '/') {
        const destination = new URL(link.href);
        destination.searchParams.set('lang', 'chosen');
        link.href = destination.href;
      }
    }
    if (link.hasAttribute('aria-current')) {
      event.preventDefault();
      return close();
    }
    const detail = { url: link.href, time: Date.now(), place: bookmark(),
      open: [...document.querySelectorAll('main details')].map(el => el.open) };
    menu.dispatchEvent(new CustomEvent('langswitch', { detail }));
    try { sessionStorage.setItem(key, JSON.stringify(detail)); } catch { /* Use the URL alone. */ }
    close();
  }));

  if (!visit) return;
  document.querySelectorAll('main details').forEach((el, i) => { el.open = !!visit.open?.[i]; });
  // Correct late layout shifts only until the reader takes over.
  let active = true;
  for (const type of ['pointerdown', 'keydown', 'wheel', 'touchstart', 'pagehide', 'hashchange']) {
    window.addEventListener(type, () => { active = false; }, { once: true, passive: true });
  }
  const restore = () => {
    if (!active) return;
    const p = visit.place;
    if (!p) return;
    const node = p.id ? document.getElementById(p.id) : p.index != null && blocks()[p.index];
    const top = node && node.getClientRects().length ? scrollY + node.getBoundingClientRect().top - p.top : p.y;
    window.scrollTo({ top, behavior: 'instant' });
  };
  const arrive = () => {
    if (!active) return;
    focus(trigger);
    restore();
  };
  document.addEventListener('DOMContentLoaded', arrive, { once: true });
  window.addEventListener('load', () => {
    arrive();
    document.fonts.ready.then(() => requestAnimationFrame(restore));
  }, { once: true });
  document.addEventListener('langsettled', restore, { once: true });
  return visit;
})(languageMenu);
