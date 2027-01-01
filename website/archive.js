// Living archive: the filters, deep links, and detail dialog on /archive/.
(() => {
  const body = document.querySelector('.archive-body');
  if (!body) return;

  const cards = Array.from(document.querySelectorAll('.archive-card'));
  const sections = Array.from(document.querySelectorAll('[data-round-section]'));
  const chips = Array.from(document.querySelectorAll('.archive-filters [data-filter]'));
  const count = document.querySelector('[data-filter-count]');

  const applyFilter = (filter) => {
    let shown = 0;
    cards.forEach((card) => {
      const visible = filter === 'all'
        || (filter === 'gated' && card.dataset.gated === 'true')
        || card.dataset.round === filter;
      card.hidden = !visible;
      if (visible) shown += 1;
    });
    sections.forEach((section) => {
      section.hidden = !section.querySelector('.archive-card:not([hidden])');
    });
    chips.forEach((chip) => {
      const on = chip.dataset.filter === filter;
      chip.classList.toggle('is-active', on);
      chip.setAttribute('aria-pressed', String(on));
    });
    if (count) count.textContent = (count.dataset.labelShown || '{count} shown').replaceAll('{count}', String(shown));
  };
  chips.forEach((chip) => chip.addEventListener('click', () => applyFilter(chip.dataset.filter)));

  const dialog = document.querySelector('[data-archive-dialog]');
  const field = (name) => dialog?.querySelector(`[data-dialog-${name}]`);
  const open = (card) => {
    if (!dialog || typeof dialog.showModal !== 'function') return;
    const img = card.querySelector('.card-visual img');
    const proof = card.querySelector('.card-native img');
    const status = card.querySelector('.card-status');
    const scores = card.querySelector('.card-scores');
    const story = card.querySelector('.card-copy p');
    field('img').src = img.src;
    field('img').alt = img.alt;
    field('round').textContent = card.querySelector('.card-round').textContent;
    field('name').textContent = card.querySelector('h3').textContent;
    field('story').textContent = story ? story.textContent : '';
    field('status').textContent = status ? status.textContent : '';
    const axes = field('scores')?.dataset.labelAxes || '(legibility / distinctiveness / balance / color / scalability / craft)';
    field('scores').textContent = scores ? `· ${scores.textContent} ${axes}` : '';
    field('proof').src = proof.src;
    field('source').href = img.getAttribute('src');
    field('source').download = `${card.id}.svg`;
    dialog.showModal();
    if (history.replaceState) history.replaceState(null, '', `#${card.id}`);
  };
  cards.forEach((card) => {
    card.addEventListener('click', (event) => {
      if (event.target.closest('a')) return;
      open(card);
    });
    card.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); open(card); }
    });
  });
  dialog?.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });

  const jump = () => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    const card = document.getElementById(id);
    if (!card || !card.classList.contains('archive-card')) return;
    applyFilter('all');
    cards.forEach((item) => item.classList.toggle('is-target', item === card));
    card.scrollIntoView({ block: 'center' });
    open(card);
  };
  window.addEventListener('hashchange', jump);
  languageMenu.addEventListener('langswitch', ({ detail }) => {
    detail.round = chips.find(chip => chip.classList.contains('is-active'))?.dataset.filter;
  });
  // A closed detail leaves its permalink behind. Only direct visits reopen it.
  if (languageVisit) applyFilter(languageVisit.round || 'all');
  else jump();
})();
