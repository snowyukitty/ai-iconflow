// First-visit language, English root only. A saved choice wins, then the country
// (Japan ja, Taiwan zh-hant), then English. Cloudflare answers /cdn-cgi/trace
// itself: no Function runs, and the address is neither stored nor sent anywhere.
(() => {
  if (location.pathname !== '/') return;
  if (new URLSearchParams(location.search).get('lang') === 'chosen') return;
  const saved = () => { try { return localStorage.getItem('iconflow-lang'); } catch { return null; } };
  const go = (path) => {
    if (['/es/', '/ja/', '/zh-hant/', '/zh-hans/'].includes(path)) location.replace(path + location.search + location.hash);
  };
  if (saved()) { go(saved()); return; }
  fetch('/cdn-cgi/trace', { signal: AbortSignal.timeout(1000) })
    .then((response) => response.text())
    .then((text) => { if (!saved()) go({ JP: '/ja/', TW: '/zh-hant/' }[/^loc=(\w\w)$/m.exec(text)?.[1]]); })
    .catch(() => {});
})();
