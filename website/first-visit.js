// Only the root chooses a language. Keep each deep link and each explicit choice.
// Cloudflare answers its own trace. Never retain the response or forward it.
(() => {
  if (location.pathname !== '/') return;
  if (new URLSearchParams(location.search).get('lang') === 'chosen') return;
  const saved = () => {
    let path;
    try { path = localStorage.getItem('iconflow-lang'); } catch { return null; }
    if (path === '/zh-hans/') {
      path = '/zh-hant/';
      try { localStorage.setItem('iconflow-lang', path); } catch { /* read-only */ }
    }
    return ['/', '/ja/', '/zh-hant/', '/es/', '/fr/'].includes(path) ? path : null;
  };
  const go = (path) => location.replace(path + location.search + location.hash);
  const choice = saved();
  if (choice) {
    if (choice !== '/') go(choice);
    return;
  }

  // A slow lookup must never move someone who has already begun reading.
  const lookup = new AbortController();
  const cancel = () => lookup.abort();
  const timeout = setTimeout(cancel, 1000);
  const events = ['pointerdown', 'keydown', 'wheel', 'hashchange', 'pagehide'];
  events.forEach((type) => window.addEventListener(type, cancel, { passive: true }));
  fetch('/cdn-cgi/trace', { signal: lookup.signal, credentials: 'omit', cache: 'no-store' })
    .then((response) => response.ok ? response.text() : '')
    .then((text) => {
      if (!lookup.signal.aborted && !saved() && /^loc=JP\r?$/m.test(text)) go('/ja/');
    })
    .catch(() => { /* English is already on screen. */ })
    .finally(() => {
      clearTimeout(timeout);
      events.forEach((type) => window.removeEventListener(type, cancel));
    });
})();
