'use strict';

let catalog;

const topics = {
  index: { title: 'All experiment cards', object: 'Card index' },
  shelves: { title: 'Tool discovery', object: 'Bookshelf' },
  bench: { title: 'Client behavior', object: 'Workbench' },
  console: { title: 'Tasks and events', object: 'Signal console' }
};

function el(tag, text, css) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (css) element.className = css;
  return element;
}

function link(text, href, css) {
  const a = el('a', text, css);
  a.href = href;
  return a;
}

function sourceUrl(card) {
  if (location.protocol === 'file:') return new URL('../' + card.path, location.href);
  return new URL('https://github.com/' + catalog.repo + '/blob/' + catalog.ref + '/' + card.path);
}

// The card rows use inline code and Markdown links. Leave everything else as text.
function inline(text, card) {
  const fragment = document.createDocumentFragment();
  const pattern = /\[([^\]\n]+)\]\(([^\s)]+)\)|`([^`\n]+)`/g;
  let end = 0;
  for (const match of text.matchAll(pattern)) {
    fragment.append(text.slice(end, match.index));
    if (match[3] !== undefined) {
      fragment.append(el('code', match[3]));
    } else {
      const label = match[1].replaceAll('`', '');
      const href = match[2];
      const url = new URL(href, sourceUrl(card));
      const localRoot = new URL('../', location.href);
      const isRepoFile = location.protocol === 'file:' && url.protocol === 'file:' &&
        url.href.startsWith(localRoot.href) && !/^[a-z][\w+.-]*:|^[/\\]/i.test(href);
      fragment.append(isRepoFile || ['https:', 'http:'].includes(url.protocol) ? link(label, url.href) : label);
    }
    end = match.index + match[0].length;
  }
  fragment.append(text.slice(end));
  return fragment;
}

function heading(title) {
  const h1 = el('h1', title);
  h1.tabIndex = -1;
  return h1;
}

function breadcrumb(entries) {
  const nav = el('nav', undefined, 'trail');
  nav.setAttribute('aria-label', 'Breadcrumb');
  nav.append(link('Lab room', '#/'));
  for (const [label, href] of entries) nav.append(' / ', href ? link(label, href) : label);
  return nav;
}

function renderRows(list, cards, group, matches = new Map()) {
  const rows = document.createDocumentFragment();
  for (const card of cards) {
    const li = el('li');
    const a = link('', '#/' + [group, card.project, card.slug].map(encodeURIComponent).join('/'));
    const time = el('time', card.date, 'row-date');
    time.dateTime = card.date;
    const arrow = el('span', '↗', 'arrow');
    arrow.setAttribute('aria-hidden', 'true');
    a.append(time, el('strong', card.title), arrow);
    li.append(a);
    for (const reason of matches.get(card) || []) {
      const p = el('p', undefined, 'match');
      p.append(el('b', reason.label + ' · '));
      if (reason.terms) p.append(reason.text);
      else p.append(link(reason.text.replace('https://github.com/', ''), reason.text));
      li.append(p);
    }
    rows.append(li);
  }
  list.replaceChildren(rows);
}

function showCollection(group, cards, queries, notice) {
  const view = document.querySelector('#collection');
  const topic = topics[group];
  const title = el('div', undefined, 'collection-title');
  title.append(el('p', group === 'index' ? 'MCP research archive' : topic.object, 'eyebrow'), heading(topic.title));
  const tabs = el('nav', undefined, 'topic-tabs');
  tabs.setAttribute('aria-label', 'Filter by topic');
  for (const [id, value] of Object.entries(topics)) {
    const a = link(id === 'index' ? 'All cards' : value.title, '#/' + id);
    if (group === id) a.setAttribute('aria-current', 'page');
    tabs.append(a);
  }
  const search = el('div', undefined, 'search-line');
  const label = el('label', 'Find evidence for a question or decision');
  label.htmlFor = 'search';
  const input = el('input');
  input.type = 'search';
  input.id = 'search';
  input.placeholder = 'Topic, discussion excerpt or GitHub PR link';
  input.value = queries.get(group) || '';
  search.append(label, input);
  const count = el('p', '', 'result-count');
  const summary = el('div');
  summary.setAttribute('role', 'status');
  const coverage = el('p');
  summary.append(coverage, count);
  const list = el('ul', undefined, 'entries');
  const selected = cards.filter(card => group === 'index' || card.card.Topic === topic.title);
  const proposal = link('Suggest an experiment ↗', proposalUrl(), 'proposal');
  const more = el('button', '', 'more');
  more.type = 'button';
  more.addEventListener('click', () => filter(true));
  function filter(expanded = false) {
    const q = input.value.trim();
    const report = q ? experimentSearch.evaluate(catalog, q, selected) : null;
    const ranked = report?.matches || [];
    coverage.hidden = !report;
    coverage.textContent = report?.coverage.message || '';
    const matches = q ? ranked.map(r => r.card) : selected;
    count.textContent = matches.length ? matches.length + (matches.length === 1 ? ' card' : ' cards') :
      (q ? 'No matching evidence here. Try all cards or paste the words of the decision.' : 'No cards filed here yet.');
    const visible = q && !expanded ? matches.slice(0, 5) : matches;
    if (visible.length < matches.length) count.textContent = 'Top ' + visible.length + ' of ' + matches.length + ' matches';
    more.hidden = visible.length === matches.length;
    more.textContent = 'Show all ' + matches.length + ' matches';
    renderRows(list, visible, group, new Map(ranked.map(r => [r.card, r.reasons])));
    proposal.href = proposalUrl(undefined, q);
    // Only a deliberate click opens GitHub. A search stays on this device.

  }
  input.addEventListener('input', () => { queries.set(group, input.value); filter(); });
  view.replaceChildren(breadcrumb([[topic.object]]), title);
  if (notice) view.append(el('p', notice));
  view.append(tabs, search, summary, list, more, proposal);
  filter();
  return view;
}

function proposalUrl(card, context = '') {
  const url = new URL('https://github.com/' + catalog.repo + '/issues/new');
  url.searchParams.set('template', 'hypothesis.yml');
  if (context) url.searchParams.set('context', context.slice(0, 1000));
  if (card) {
    url.searchParams.set('project', card.project);
    url.searchParams.set('related', 'https://github.com/' + catalog.repo + '/blob/' + catalog.ref + '/' + card.path);
  }
  return url.href;
}

function testDiagram(diagram) {
  const figure = el('figure', undefined, 'test-diagram');
  figure.append(el('figcaption', 'What was tested'));
  const node = (label, text, style) => {
    const box = el('div', undefined, 'test-node ' + style);
    box.append(el('b', label), document.createTextNode(text));
    return box;
  };
  const arrow = () => {
    const mark = el('span', '↓', 'test-arrow');
    mark.setAttribute('aria-hidden', 'true');
    return mark;
  };
  figure.append(node('Setup', diagram.setup, 'test-setup'), arrow());
  const branches = el('ul', undefined, 'test-paths');
  const sameMeasure = diagram.paths.every(path => path.measure === diagram.paths[0].measure);
  for (const path of diagram.paths) {
    const branch = el('li');
    branch.append(node('Test', path.condition, 'test-condition'));
    if (!sameMeasure) branch.append(arrow(), node('Measure', path.measure, 'test-measure'));
    branches.append(branch);
  }
  figure.append(branches);
  if (sameMeasure) figure.append(arrow(), node('Measure', diagram.paths[0].measure, 'test-measure'));
  return figure;
}

function showCard(group, card, project, query) {
  const view = document.querySelector('#reader');
  const record = el('div', undefined, 'record');
  record.append(el('p', project.title + ' · ' + card.date + (card.date_end ? ' to ' + card.date_end : ''), 'meta'), heading(card.title));
  const question = el('p', undefined, 'question');
  question.append(inline(card.question, card));
  record.append(question);
  if (card.diagram) record.append(testDiagram(card.diagram));
  if (card.card.Context) {
    const p = el('p');
    p.append(inline(card.card.Context, card));
    record.append(el('h2', 'Decision context'), p);
  }
  const citations = card.threads.length ? card.threads : project.threads;
  if (citations.length) {
    const references = el('ul');
    for (const url of citations) {
      const li = el('li');
      li.append(link(url.replace('https://github.com/', ''), url));
      references.append(li);
    }
    record.append(el('h2', card.threads.length ? 'Cited in this experiment' : 'Project background'), references);
  }
  for (const [label, lines] of [['Results', card.results], ['Main limits', card.limits]]) {
    if (!lines.length) continue;
    const list = el('ul');
    for (const line of lines) {
      const li = el('li');
      li.append(inline(line, card));
      list.append(li);
    }
    record.append(el('h2', label), list);
  }
  const details = el('details');
  const rows = el('dl');
  for (const [key, value] of Object.entries(card.card)) {
    if (!key.trim() || key === 'Question' || key === 'Context' || !value) continue;
    const dd = el('dd');
    dd.append(inline(value, card));
    rows.append(el('dt', key), dd);
  }
  details.append(el('summary', 'Method, checks and evidence'), rows);
  record.append(details, link('Open full source card ↗', sourceUrl(card).href, 'source'), link('Suggest a follow-up ↗', proposalUrl(card, query), 'proposal'));
  view.replaceChildren(breadcrumb([[topics[group].title, '#/' + group], ['Experiment card']]), record);
  return view;
}

// Keep idle motion on the illustrated home view. A deliberate press also works
// with reduced motion, where the punchline is a still illustration.
function setupMishaps(home) {
  const scene = home.querySelector('.room-art');
  const button = home.querySelector('#mishap-button');
  const note = home.querySelector('#mishap-note');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const descriptions = {
    stamp: 'The desk robot’s hand flies off to stamp the calendar.',
    receipt: 'The printer receipt folds into a bird and flies back into the slot.',
    pencil: 'The pencil races across the floor. Its snail nearly misses the ride.'
  };
  let remaining = [];
  let previous;
  let timer;
  let inView = false;

  function reset() {
    clearTimeout(timer);
    delete scene.dataset.mishap;
    note.textContent = '';
    if (home.hidden || document.hidden || !inView || reduced.matches) return;
    const delay = previous ? 18000 + Math.random() * 14000 : 1700 + Math.random() * 1500;
    timer = setTimeout(() => play(false), delay);
  }

  function play(manual) {
    clearTimeout(timer);
    if (home.hidden || document.hidden || (!manual && (!inView || reduced.matches))) return;
    if (!remaining.length) remaining = Object.keys(descriptions);
    const choices = remaining.filter(name => name !== previous);
    const next = choices[Math.floor(Math.random() * choices.length)];
    remaining = remaining.filter(name => name !== next);
    previous = next;
    scene.dataset.mishap = next;
    if (manual) note.textContent = descriptions[next];
    if (!reduced.matches) timer = setTimeout(reset, 3000);
  }

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting && entry.intersectionRatio >= 0.1;
      reset();
    }, { threshold: [0, 0.1] }).observe(scene);
  }
  document.addEventListener('visibilitychange', reset);
  reduced.addEventListener('change', reset);
  button.addEventListener('click', () => play(true));
  button.hidden = false;
  return reset;
}

function start() {
  const cards = [...catalog.experiments].sort((a, b) =>
    b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  const projects = new Map(catalog.projects.map(project => [project.id, project]));
  const queries = new Map();
  document.querySelector('#context-entry').addEventListener('submit', event => {
    event.preventDefault();
    queries.set('index', document.querySelector('#decision').value);
    location.hash = '/index';
  });
  const home = document.querySelector('#home');
  const resetMishaps = setupMishaps(home);
  document.querySelector('#total').textContent = cards.length + ' cards / ' + projects.size + ' projects';
  renderRows(document.querySelector('#recent'), cards.slice(0, 3), 'index');

  function route(moveFocus) {
    const parts = location.hash.replace(/^#\/?/, '').split('/');
    const [id, project, slug] = parts;
    const group = Object.hasOwn(topics, id) ? id : 'index';
    let view = home;
    if (id) {
      const card = parts.length === 3 && cards.find(e => e.project === project && e.slug === slug);
      if (card) view = showCard(group, card, projects.get(card.project), queries.get(group));
      else view = showCollection(group, cards, queries, !Object.hasOwn(topics, id) || parts.length > 1 ?
        'This room link could not be found. Browse the cards below.' : '');
    }
    for (const section of [home, document.querySelector('#collection'), document.querySelector('#reader')]) {
      section.hidden = section !== view;
    }
    resetMishaps();
    for (const [selector, active] of [['#room-nav', view === home], ['#index-nav', group === 'index' && view !== home]]) {
      const nav = document.querySelector(selector);
      if (active) nav.setAttribute('aria-current', 'page');
      else nav.removeAttribute('aria-current');
    }
    const h1 = view.querySelector('h1');
    document.title = h1.textContent.replace(/\.$/, '') + ' · Carbon-Based Content';
    if (moveFocus) {
      h1.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }
  document.querySelector('.skip').addEventListener('click', event => {
    event.preventDefault();
    document.querySelector('#main').focus();
  });
  window.addEventListener('hashchange', () => route(true));
  route(false);
}
async function openRoom() {
  // A checkout includes an offline snapshot. A hosted room can read a newer card index.
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    try {
      const index = document.querySelector('link[rel="alternate"][type="application/json"]');
      const response = await fetch(index.href, { signal: AbortSignal.timeout(4500) });
      if (response.ok) {
        const live = await response.json();
        if (Array.isArray(live.projects) && Array.isArray(live.experiments) && live.repo && live.ref) catalog = live;
      }
    } catch {
      // The published snapshot also serves readers while the index host is unavailable.
    }
  }
  if (!catalog && typeof roomCatalog !== 'undefined') catalog = roomCatalog;
  if (catalog) start();
  else document.querySelector('#load-error').hidden = false;
}
openRoom();
