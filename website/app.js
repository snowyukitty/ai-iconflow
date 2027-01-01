document.documentElement.classList.add('js');

const header = document.querySelector('[data-header]');
const menuButton = document.querySelector('[data-menu]');
const nav = document.querySelector('#site-nav');
const languageMenu = document.querySelector('.lang-menu');

const updateHeader = () => header?.classList.toggle('is-scrolled', window.scrollY > 24);
updateHeader();
window.addEventListener('scroll', updateHeader, { passive: true });

// Every visitor-facing string lives in the markup so the language builds can
// translate it; the English default stays here as the fallback.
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
  if (event.key === 'Escape' && menuButton?.getAttribute('aria-expanded') === 'true') { setMenu(false); menuButton.focus(); }
});
document.addEventListener('click', (event) => {
  if (menuButton?.getAttribute('aria-expanded') === 'true' && !event.target.closest('.site-header')) setMenu(false);
});

// Tabbing past the menu closes it, or it would cover the thing now in focus.
document.querySelector('.site-header')?.addEventListener('focusout', (event) => {
  if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget) && menuButton) setMenu(false);
});

nav?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => { if (menuButton) setMenu(false); }));

document.querySelectorAll('[data-copy-command]').forEach((copyButton) => {
  copyButton.addEventListener('click', async () => {
    const selector = copyButton.dataset.copyTarget;
    const source = selector
      ? document.querySelector(selector)
      : document.querySelector('[data-install-command]');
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

// A gallery case can point directly to a radio in the starter sheet.
// Preserve normal keyboard behavior and never add a history entry per arrow key.
const starters = document.querySelector('.starter-grid');
if (starters) {
  const showStarter = () => {
    const radio = document.getElementById(location.hash.slice(1));
    if (!radio?.matches('.starter-radio') || !starters.contains(radio)) return;
    radio.checked = true;
    radio.focus({ preventScroll: true });
    starters.scrollIntoView({ block: 'center', behavior: 'instant' });
  };
  window.addEventListener('hashchange', showStarter);
  window.addEventListener('load', showStarter, { once: true });
  starters.addEventListener('change', (event) => {
    const radio = event.target;
    if (radio.matches('.starter-radio:checked') && location.hash.startsWith('#starter-')) {
      history.replaceState(history.state, '', '#' + radio.id);
    }
  });
}

// Native details and plain links still work without scripts. Carry a visitor's
// exact place across translations, including shared gallery case anchors.
if (languageMenu) {
  const trigger = languageMenu.querySelector('summary');
  const links = languageMenu.querySelectorAll('a');
  const keepPlace = () => links.forEach((link) => {
    link.search = location.search;
    link.hash = location.hash;
  });
  keepPlace();
  languageMenu.addEventListener('toggle', () => {
    if (!languageMenu.open) return;
    keepPlace();
    if (menuButton) setMenu(false);
  });
  window.addEventListener('hashchange', keepPlace);
  links.forEach((link) => link.addEventListener('click', () => {
    try {
      localStorage.setItem('iconflow-lang', link.dataset.home);
    } catch {
      if (link.pathname === '/') {
        const destination = new URL(link.href);
        destination.searchParams.set('lang', 'chosen');
        link.href = destination.href;
      }
    }
    languageMenu.open = false;
  }));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && languageMenu.open) {
      languageMenu.open = false;
      trigger.focus();
    }
  });
  document.addEventListener('click', (event) => {
    if (!languageMenu.contains(event.target)) languageMenu.open = false;
  });
  document.addEventListener('focusin', (event) => {
    if (!languageMenu.contains(event.target)) languageMenu.open = false;
  });
}
