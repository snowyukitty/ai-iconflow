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

const fold = (text) => text.toLocaleLowerCase(document.documentElement.lang)
  .normalize('NFD').replace(/[\u0300-\u036f]/g, '').normalize('NFC');

// The reader's term may only exist in the previous translation. Keep the
// matching case IDs across editions until the next edit to the search box.
let priorMatches;
const matchesTerm = (card, query) => priorMatches
  ? priorMatches.has(card.id) : card.dataset.search.includes(query);

const render = () => {
  const query = fold(search.value.trim());
  let count = 0;
  cards.forEach((element) => {
    const matchesWorld = !worldFilter.value || element.dataset.world === worldFilter.value;
    const matchesTechnique = !techniqueFilter.value || element.dataset.technique === techniqueFilter.value;
    const matchesQuery = !query || matchesTerm(element, query);
    element.hidden = !(matchesWorld && matchesTechnique && matchesQuery) || (comparing() && !element.dataset.original);
    if (!element.hidden) count += 1;
  });
  empty.hidden = count !== 0;
  const labels = status.dataset;
  const format = comparing() ? (count === 1 ? labels.labelSingle : labels.labelRedraws) : labels.labelCount;
  status.textContent = format.replace('{count}', count).replace('{total}', cases.length);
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

const setView = (mode) => {
  grid.dataset.view = mode;
  cards.forEach((element) => {
    const image = element.querySelector('.gallery-art img[data-color]');
    image.src = comparing() ? image.dataset.color : image.dataset[mode];
    if (comparing() && element.dataset.original && !element.querySelector('.gallery-original')) {
      const original = document.createElement('img');
      original.className = 'gallery-original';
      original.alt = detail.dataset.labelOriginal + ' · ' + image.alt;
      original.loading = 'lazy';
      original.src = element.dataset.thumb;
      original.width = original.height = 96;
      image.closest('.gallery-art').prepend(original);
      // The August tab icon is its own approved raster, not the vector at CSS size.
      const pair = element.querySelector('.gallery-today').cloneNode(true);
      pair.className = 'gallery-august';
      for (const icon of pair.querySelectorAll('img')) icon.src = element.dataset.august;
      element.querySelector('.gallery-native').prepend(pair);
    }
    const size = mode === 'native' ? 16 : mode === 'silhouette' ? 128 : 112;
    image.width = size;
    image.height = size;
  });
  render();
  views.querySelectorAll('button').forEach((item) => item.setAttribute('aria-pressed', String(item.dataset.view === mode)));
};

views.addEventListener('click', (event) => {
  const button = event.target.closest('[data-view]');
  if (!button) return;
  const here = readingPlace();
  setView(button.dataset.view);
  resumeReading(here);
});

const order = document.querySelector('[data-order]');
languageMenu.addEventListener('langswitch', ({ detail }) => {
  if (!cases.length) return;
  const query = fold(search.value.trim());
  detail.gallery = { view: grid.dataset.view, order: order.value, query: search.value,
    world: worldFilter.value, technique: techniqueFilter.value,
    matches: query ? cards.filter(card => matchesTerm(card, query)).map(card => card.id) : null };
});
order.addEventListener('change', (event) => {
  const here = readingPlace();
  const ordered = event.target.value === 'number' ? cases.map((item) => cardFor(item.id)) : cards;
  grid.append(...ordered);
  resumeReading(here);
});

const startView = (mode) => {
  if (!cases.length) return;
  priorMatches = null;
  search.value = worldFilter.value = techniqueFilter.value = '';
  views.querySelector('[data-view="' + mode + '"]').click();
};

document.querySelector('[data-browse]').addEventListener('click', () => startView('color'));
document.querySelector('[data-compare]').addEventListener('click', () => startView('compare'));

const renderFilters = () => {
  for (const [field, select] of [['world', worldFilter], ['technique', techniqueFilter]]) {
    const options = new Map();
    for (const item of cases) {
      const id = item[field];
      if (!options.has(id)) {
        const selector = field === 'world' ? '.gallery-coordinate span' : '.gallery-style';
        const label = cardFor(item.id).querySelector(selector).textContent;
        options.set(id, { label, count: 0 });
      }
      options.get(id).count += 1;
    }
    const collator = new Intl.Collator(document.documentElement.lang);
    const sorted = [...options].sort(([, a], [, b]) => collator.compare(a.label, b.label));
    for (const [value, { label, count }] of sorted) {
      select.add(new Option(`${label} (${count})`, value));
    }
  }
};

// The cards are the source of localized readings. Keep the linked evidence,
// case titles, preset names and hashes identical across languages.
const openCase = (item) => {
  const card = cardFor(item.id);
  const original = card.dataset.original;
  const noun = escapeHtml(card.querySelector('.gallery-art img[data-color]').alt);
  const reading = (selector) => escapeHtml(card.querySelector(selector).textContent);
  const ui = (key) => escapeHtml(detail.dataset[key]
    .replace('{title}', () => item.title)
    .replace('{number}', String(item.number).padStart(3, '0')));
  const first = original ? `<a class="case-first" href="${escapeHtml(original)}">
    <img src="${escapeHtml(card.dataset.thumb)}" width="88" height="88" alt="">
    <span>${ui('labelOriginal')} ↗</span></a>` : '';
  dialog.querySelector('.case-pixel-proof').innerHTML = `
    <span>${ui('labelProof')}</span>
    <img src="${assetUrl(item, 'native')}" width="16" height="16" alt="${ui('labelRender')}">
    <img class="on-dark" src="${assetUrl(item, 'native')}" width="16" height="16" alt="">`;
  detail.innerHTML = `
    <article class="case-detail">
      <div class="case-detail-art">
        <p>${ui('labelVector')}</p>
        <img class="case-vector" src="${assetUrl(item, 'svg')}" width="256" height="256" alt="${noun}">
        ${first}
        <figure><img src="${assetUrl(item, 'silhouette')}" width="128" height="128" alt="${ui('labelShape')}"><figcaption>${ui('labelScale')}</figcaption></figure>
      </div>
      <div class="case-detail-copy">
        <p class="section-kicker">${ui('labelCase')} · ${reading('.gallery-coordinate span')}</p>
        <h2 id="case-dialog-title" lang="en" translate="no">${escapeHtml(item.title)}</h2>
        <p class="case-detail-job">${reading('.gallery-job')}</p>
        <dl><div><dt>${ui('labelSubject')}</dt><dd>${noun}</dd></div><div><dt>${ui('labelEssence')}</dt><dd>${escapeHtml(card.dataset.labelEssence)}</dd></div><div><dt>${ui('labelAvoided')}</dt><dd>${escapeHtml(card.dataset.labelAvoided)}</dd></div><div><dt>${ui('labelDevice')}</dt><dd>${reading('.gallery-device')}</dd></div></dl>
        <a class="case-starter" href="../how-icons-are-made/#starter-${encodeURIComponent(item.technique)}">
          <span>${reading('.gallery-style')} →</span>
          <code translate="no">iconflow new ${escapeHtml(item.technique)}</code>
        </a>
        <div class="case-links"><a href="${assetUrl(item, 'svg')}">${ui('labelSvg')}</a><a href="${assetUrl(item, 'proof')}">${ui('labelPng')}</a><a href="${assetUrl(item, 'receipt')}">${ui('labelReceipt')}</a><a href="${assetUrl(item, 'case')}">${ui('labelRecord')}</a></div>
      </div>
    </article>`;
  dialog.showModal();
  detail.scrollTop = 0;
};

worldFilter.addEventListener('change', render);
techniqueFilter.addEventListener('change', render);
document.querySelector('[data-gallery-reset]').addEventListener('click', () => {
  priorMatches = null;
  search.value = worldFilter.value = techniqueFilter.value = '';
  render();
  search.focus();
});

search.addEventListener('input', () => {
  priorMatches = null;
  render();
});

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
    for (const item of cases) {
      const card = cardFor(item.id);
      card.dataset.search = fold([
        card.textContent, card.querySelector('.gallery-art img[data-color]').alt,
        card.dataset.labelEssence, item.world, item.technique, item.noun, item.user_job, item.essence, item.signature,
      ].join(' '));
    }
    document.querySelector('[data-gallery-controls]').hidden = false;
    views.hidden = false;
    document.querySelector('[data-compare]').hidden = false;
    renderFilters();
    const saved = languageVisit?.gallery;
    if (saved) {
      search.value = saved.query;
      if (Array.isArray(saved.matches)) priorMatches = new Set(saved.matches);
      worldFilter.value = saved.world;
      techniqueFilter.value = saved.technique;
      order.value = saved.order;
      if (order.value === 'number') grid.append(...cases.map(item => cardFor(item.id)));
      setView(saved.view || 'color');
      document.dispatchEvent(new Event('langsettled'));
    } else render();
  })
  .catch((error) => {
    grid.setAttribute('aria-busy', 'false');
    status.textContent = status.dataset.labelFallback;
    console.warn('Gallery enhancement unavailable:', error.message);
  });
