const grid = document.querySelector('[data-gallery-grid]');
const worldFilter = document.querySelector('[data-gallery-world]');
const techniqueFilter = document.querySelector('[data-gallery-technique]');
const search = document.querySelector('[data-gallery-search]');
const status = document.querySelector('#gallery-status');
const dialog = document.querySelector('[data-case-dialog]');
const detail = document.querySelector('[data-case-detail]');

let cases = [];
const comparing = () => grid.dataset.view === 'compare';
const cardFor = (id) => document.getElementById('case-' + id);
const assetUrl = (item, key) => escapeHtml(item.assets[key] + '?v=' + item.source_sha256.slice(0, 12));

const escapeHtml = (value) => String(value).replace(/[&<>'"]/g, (character) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;',
}[character]));

const cards = [...grid.querySelectorAll('[data-case-id]')];
const empty = document.querySelector('[data-gallery-empty]');
const views = document.querySelector('[data-gallery-views]');

const render = () => {
  const query = search.value.trim().toLocaleLowerCase();
  let count = 0;
  cards.forEach((element) => {
    const matchesWorld = !worldFilter.value || element.dataset.world === worldFilter.value;
    const matchesTechnique = !techniqueFilter.value || element.dataset.technique === techniqueFilter.value;
    const haystack = `${element.textContent} ${element.querySelector('.gallery-art img[data-color]').alt}`.toLocaleLowerCase();
    const matchesQuery = !query || haystack.includes(query);
    element.hidden = !(matchesWorld && matchesTechnique && matchesQuery) || (comparing() && !element.dataset.original);
    if (!element.hidden) count += 1;
  });
  empty.hidden = count !== 0;
  status.textContent = comparing() ? `Showing ${count} ${count === 1 ? 'redraw' : 'redraws'} · August on the left` : `Showing ${count} of ${cases.length} proofed cases`;
};

// Keep the first drawing in sight when a new grid density changes the page height.
const readingPlace = () => {
  const edge = views.getBoundingClientRect().bottom;
  if (grid.getBoundingClientRect().top >= edge) return null;
  return [...grid.children].find((card) => !card.hidden && card.getBoundingClientRect().bottom > edge + 40);
};
const resumeReading = (card) => {
  if (!card) return;
  const target = card.hidden ? grid.querySelector('.gallery-card:not([hidden])') : card;
  (target || empty).scrollIntoView({ block: 'start', behavior: 'instant' });
};

views.addEventListener('click', (event) => {
  const button = event.target.closest('[data-view]');
  if (!button) return;
  const here = readingPlace();
  const mode = button.dataset.view;
  grid.dataset.view = mode;
  cards.forEach((element) => {
    const image = element.querySelector('.gallery-art img[data-color]');
    image.src = comparing() ? image.dataset.color : image.dataset[mode];
    if (comparing() && element.dataset.original && !element.querySelector('.gallery-original')) {
      const original = document.createElement('img');
      original.className = 'gallery-original';
      original.alt = 'August drawing of ' + image.alt;
      original.loading = 'lazy';
      original.src = element.dataset.thumb;
      original.width = original.height = 96;
      image.closest('.gallery-art').prepend(original);
    }
    const size = mode === 'native' ? 16 : mode === 'silhouette' ? 128 : 112;
    image.width = size;
    image.height = size;
  });
  render();
  resumeReading(here);
  views.querySelectorAll('button').forEach((item) => item.setAttribute('aria-pressed', String(item === button)));
});

document.querySelector('[data-order]').addEventListener('change', (event) => {
  const here = readingPlace();
  const ordered = event.target.value === 'number' ? cases.map((item) => cardFor(item.id)) : cards;
  grid.append(...ordered);
  resumeReading(here);
});

const startView = (mode) => {
  if (!cases.length) return;
  search.value = worldFilter.value = techniqueFilter.value = '';
  views.querySelector('[data-view="' + mode + '"]').click();
};

document.querySelector('[data-browse]').addEventListener('click', () => startView('color'));
document.querySelector('[data-compare]').addEventListener('click', () => startView('compare'));

const renderFilters = () => {
  for (const [field, select] of [['world', worldFilter], ['technique', techniqueFilter]]) {
    const values = [...new Set(cases.map((item) => item[field]))].sort();
    for (const value of values) {
      const count = cases.filter((item) => item[field] === value).length;
      select.add(new Option(`${value} (${count})`, value));
    }
  }
};

const openCase = (item) => {
  const original = cardFor(item.id).dataset.original;
  const first = original ? `<a class="case-first" href="${escapeHtml(original)}">
    <img src="${escapeHtml(cardFor(item.id).dataset.thumb)}" width="88" height="88" alt="">
    <span>August original ↗</span></a>` : '';
  detail.innerHTML = `
    <article class="case-detail">
      <div class="case-detail-art">
        <p>Editable SVG · displayed as vector</p>
        <img class="case-vector" src="${assetUrl(item, 'svg')}" width="256" height="256" alt="${escapeHtml(item.noun)}">
        <div class="case-pixel-proof"><span>Actual 16×16</span><img src="${assetUrl(item, 'native')}" width="16" height="16" alt="Exact native render of ${escapeHtml(item.title)}"><img class="on-dark" src="${assetUrl(item, 'native')}" width="16" height="16" alt=""></div>
        <figure><img src="${assetUrl(item, 'silhouette')}" width="128" height="128" alt="${escapeHtml(item.title)} silhouette"><figcaption>128px silhouette · shown at 1:1</figcaption></figure>
      </div>
      <div class="case-detail-copy">
        <p class="section-kicker">Case ${String(item.number).padStart(3, '0')} · ${escapeHtml(item.world)} / ${escapeHtml(item.technique)}</p>
        <h2 id="case-dialog-title">${escapeHtml(item.title)}</h2>
        <p class="case-detail-job">${escapeHtml(item.user_job)}</p>
        <dl><div><dt>Noun</dt><dd>${escapeHtml(item.noun)}</dd></div><div><dt>Essence</dt><dd>${escapeHtml(item.essence)}</dd></div><div><dt>Avoided</dt><dd>${escapeHtml(item.cliche)}</dd></div><div><dt>Signature</dt><dd>${escapeHtml(item.signature)}</dd></div></dl>
        ${first}
        <div class="case-links"><a href="${escapeHtml(item.assets.svg)}">SVG source</a><a href="${escapeHtml(item.assets.proof)}">128px proof</a><a href="${escapeHtml(item.assets.receipt)}">Receipt</a><a href="${escapeHtml(item.assets.case)}">Case record</a></div>
      </div>
    </article>`;
  dialog.showModal();
  dialog.scrollTop = 0;
};

worldFilter.addEventListener('change', render);
techniqueFilter.addEventListener('change', render);
document.querySelector('[data-gallery-reset]').addEventListener('click', () => {
  search.value = worldFilter.value = techniqueFilter.value = '';
  render();
  search.focus();
});

search.addEventListener('input', render);

document.querySelector('[data-featured]').addEventListener('click', (event) => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const item = cases.find((entry) => entry.id === 'printmaking-brayer');
  if (item) {
    event.preventDefault();
    openCase(item);
  }
});

grid.addEventListener('click', (event) => {
  const button = event.target.closest('[data-open-case]');
  if (!button) return;
  const item = cases.find((candidate) => candidate.id === button.dataset.openCase);
  if (item && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    openCase(item);
  }
});

dialog.addEventListener('click', (event) => {
  if (event.target === dialog) dialog.close();
});

fetch('/assets/gallery/catalog.json?v=' + grid.dataset.edition)
  .then((response) => {
    if (!response.ok) throw new Error(`catalog returned ${response.status}`);
    return response.json();
  })
  .then((catalog) => {
    if (catalog.case_count !== 100 || catalog.cases.length !== 100) throw new Error('catalog is not the 100-case edition');
    if (!catalog.cases.every((entry) => cardFor(entry.id))) throw new Error('catalog IDs differ from page');
    cases = catalog.cases;
    document.querySelector('[data-gallery-controls]').hidden = false;
    views.hidden = false;
    document.querySelector('[data-compare]').hidden = false;
    renderFilters();
    render();
  })
  .catch((error) => {
    grid.setAttribute('aria-busy', 'false');
    status.textContent = 'Showing 100 cases. You can still open the case records while previews are unavailable.';
    console.warn('Gallery enhancement unavailable:', error.message);
  });
