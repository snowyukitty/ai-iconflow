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
  if (languageVisit) {
    const chosen = document.getElementById(languageVisit.starter);
    if (chosen?.matches('.starter-radio')) chosen.checked = true;
  } else window.addEventListener('load', showStarter, { once: true });
  languageMenu?.addEventListener('langswitch', ({ detail }) => {
    detail.starter = starters.querySelector(':checked')?.id;
  });
  starters.addEventListener('change', (event) => {
    const radio = event.target;
    if (radio.matches('.starter-radio:checked') && location.hash.startsWith('#starter-')) {
      history.replaceState(history.state, '', '#' + radio.id);
    }
  });
}
