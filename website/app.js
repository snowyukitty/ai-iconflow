document.documentElement.classList.add('js');

const header = document.querySelector('[data-header]');
const menuButton = document.querySelector('[data-menu]');
const nav = document.querySelector('#site-nav');

const updateHeader = () => header?.classList.toggle('is-scrolled', window.scrollY > 24);
updateHeader();
window.addEventListener('scroll', updateHeader, { passive: true });

// Every visitor-facing string lives in the markup so the language builds can
// translate it; the English default stays here as the fallback.
const label = (element, name, fallback) => element?.dataset?.[name] || fallback;

const setMenu = (open) => {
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

// A language somebody picked beats the one guessed from their country.
document.querySelectorAll('.lang-menu a').forEach((link) => link.addEventListener('click', () => {
  const root = /^\/(?:es|ja|zh-hant|zh-hans)\//.exec(link.pathname)?.[0] || '/';
  try { localStorage.setItem('iconflow-lang', root); } catch { link.search = '?lang=chosen'; }   // storage refused: say it in the address
}));
document.addEventListener('click', (event) => {
  document.querySelectorAll('.lang-menu[open]').forEach((menu) => { if (!menu.contains(event.target)) menu.open = false; });
});
