'use strict';

let catalog;

// The objects in the room picture. Each opens the card index filtered to its topic.
// Their old routes (#/shelves and so on) still work.
const rooms = {
  shelves: { topic: 'tool-discovery', object: 'Bookshelf' },
  bench: { topic: 'client-behavior', object: 'Workbench' },
  console: { topic: 'tasks-and-events', object: 'Signal console' }
};
const filters = experimentFilters;
// How many models show before "More models".
const SHOWN_MODELS = 6;

function indexHref(query) {
  return '#/index' + (query ? '?' + query : '');
}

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

function historyUrl(card) {
  return 'https://github.com/' + catalog.repo + '/commits/' + catalog.ref + '/' + card.path;
}

// The last commit that touched the card, from GitHub's public API. A hosted room reads cards.json from the
// same branch, so the date matches the card shown. Nothing is shown if the request fails.
async function lastChanged(card) {
  const url = 'https://api.github.com/repos/' + catalog.repo + '/commits?sha=' + encodeURIComponent(catalog.ref) +
    '&path=' + encodeURIComponent(card.path) + '&per_page=1';
  const response = await fetch(url, { headers: { Accept: 'application/vnd.github+json' }, signal: AbortSignal.timeout(4500) });
  if (!response.ok) return null;
  const [commit] = await response.json();
  const at = commit?.commit?.committer?.date;
  // In the reader's time zone, as YYYY-MM-DD.
  return at ? new Date(at).toLocaleDateString('en-CA') : null;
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

function renderRows(list, cards, back, matches = new Map()) {
  const rows = document.createDocumentFragment();
  for (const card of cards) {
    const li = el('li');
    const path = ['index', card.project, card.slug].map(encodeURIComponent).join('/');
    const a = link('', '#/' + path + (back ? '?' + back : ''));
    const time = el('time', card.date, 'row-date');
    time.dateTime = card.date;
    const arrow = el('span', '↗', 'arrow');
    arrow.setAttribute('aria-hidden', 'true');
    const title = el('span', undefined, 'row-title');
    title.append(el('strong', card.title));
    // A planned card has no results yet, so the list says so before it is opened.
    if (card.status === 'planned') title.append(' ', el('span', 'Planned', 'row-status'));
    if (card.kind === 'survey') title.append(' ', el('span', 'Survey', 'row-status row-kind'));
    a.append(time, title, arrow);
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

function filterPanel(cards, state, open, change) {
  const panel = el('div', undefined, 'filters');
  for (const facet of filters.facets) {
    const chosen = state.get(facet.id) || new Set();
    const options = filters.options(cards, state, facet.id).filter(o => o.count || chosen.has(o.value));
    if (!options.length) continue;
    const group = el('div', undefined, 'facet');
    group.setAttribute('role', 'group');
    const name = el('span', facet.label, 'facet-name');
    name.id = 'facet-' + facet.id;
    group.setAttribute('aria-labelledby', name.id);
    group.append(name);
    const foldable = facet.id === 'model' && options.length > SHOWN_MODELS + 1;
    const folded = foldable && !open.has(facet.id);
    const shown = folded ? options.filter((o, i) => i < SHOWN_MODELS || chosen.has(o.value)) : options;
    for (const option of shown) {
      const button = el('button', option.label, 'chip');
      button.type = 'button';
      button.dataset.facet = facet.id;
      button.dataset.value = option.value;
      button.setAttribute('aria-pressed', String(chosen.has(option.value)));
      const count = el('span', String(option.count), 'chip-count');
      count.setAttribute('aria-label', option.count + (option.count === 1 ? ' card' : ' cards'));
      button.append(count);
      button.addEventListener('click', () => change(filters.toggle(state, facet.id, option.value), button));
      group.append(button);
    }
    if (foldable) {
      const more = el('button', folded ? 'More models (' + (options.length - shown.length) + ')' : 'Fewer models', 'chip-more');
      more.type = 'button';
      more.dataset.facet = facet.id;
      more.dataset.value = '';
      more.addEventListener('click', () => {
        if (folded) open.add(facet.id);
        else open.delete(facet.id);
        change(state, more);
      });
      group.append(more);
    }
    panel.append(group);
  }
  if (state.size) {
    const clear = el('button', 'Clear filters', 'chip-more clear');
    clear.type = 'button';
    clear.addEventListener('click', () => change(new Map()));
    panel.append(clear);
  }
  return panel;
}

function showCollection(cards, queries, state, notice) {
  const view = document.querySelector('#collection');
  const title = el('div', undefined, 'collection-title');
  const eyebrow = el('p', '', 'eyebrow');
  const h1 = heading('');
  title.append(eyebrow, h1);
  const panel = el('div');
  const search = el('div', undefined, 'search-line');
  const label = el('label', 'Find evidence for a question or decision');
  label.htmlFor = 'search';
  const input = el('input');
  input.type = 'search';
  input.id = 'search';
  input.placeholder = 'Topic, discussion excerpt or GitHub PR link';
  input.value = queries.get('index') || '';
  search.append(label, input);
  const count = el('p', '', 'result-count');
  const summary = el('div');
  summary.setAttribute('role', 'status');
  const coverage = el('p');
  summary.append(coverage, count);
  const list = el('ul', undefined, 'entries');
  const proposal = link('Suggest an experiment ↗', proposalUrl(), 'proposal');
  const more = el('button', '', 'more');
  more.type = 'button';
  more.addEventListener('click', () => filter(true));
  const open = new Set();
  let selected = [];

  // A chip changes the address without a new history entry, and keeps focus on the chip.
  function change(next, from) {
    state = next;
    history.replaceState(null, '', indexHref(filters.serialize(state)));
    render();
    const again = from && panel.querySelector('[data-facet="' + from.dataset.facet + '"][data-value="' + CSS.escape(from.dataset.value) + '"]');
    (again || h1).focus({ preventScroll: true });
  }
  function render() {
    const topics = state.get('topic');
    const room = state.size === 1 && topics?.size === 1 && Object.values(rooms).find(r => topics.has(r.topic));
    eyebrow.textContent = room ? room.object : 'MCP research archive';
    h1.textContent = room ? filters.label('topic', room.topic) : state.size ? 'Cards and surveys' : 'All cards and surveys';
    panel.replaceChildren(filterPanel(cards, state, open, change));
    selected = filters.apply(cards, state);
    filter();
  }
  function filter(expanded = false) {
    const q = input.value.trim();
    const report = q ? experimentSearch.evaluate(catalog, q, selected) : null;
    const ranked = report?.matches || [];
    coverage.hidden = !report;
    coverage.textContent = report?.coverage.message || '';
    const matches = q ? ranked.map(r => r.card) : selected;
    count.textContent = matches.length ? matches.length + (matches.length === 1 ? ' card' : ' cards') :
      (q ? 'No matching evidence here. Try fewer filters or paste the words of the decision.' : state.size ? 'No cards match these filters.' : 'No cards are published yet.');
    const visible = q && !expanded ? matches.slice(0, 5) : matches;
    if (visible.length < matches.length) count.textContent = 'Top ' + visible.length + ' of ' + matches.length + ' matches';
    more.hidden = visible.length === matches.length;
    more.textContent = 'Show all ' + matches.length + ' matches';
    renderRows(list, visible, filters.serialize(state), new Map(ranked.map(r => [r.card, r.reasons])));
    proposal.href = proposalUrl(undefined, q);
    // Only a deliberate click opens GitHub. A search stays on this device.
  }
  input.addEventListener('input', () => { queries.set('index', input.value); filter(); });
  view.replaceChildren(breadcrumb([['Card index']]), title);
  if (notice) view.append(el('p', notice));
  view.append(panel, search, summary, list, more);
  if (!cards.length && catalog.ideas?.length) {
    view.append(link('Browse untested ideas ↗', '#/ideas', 'source'));
  }
  view.append(proposal);
  render();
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
  const node = (label, text, style, name, baseline) => {
    const box = el('div', undefined, 'test-node ' + style);
    const head = el('b', label);
    if (name) head.append(' ', el('code', name));
    if (baseline) head.append(' ', el('span', 'baseline', 'baseline'));
    box.append(head, document.createTextNode(text));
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
    // A branch named after its arm shows that name. testN IDs are placeholders. Branches with their own
    // measures are parts of a bundled study.
    const named = sameMeasure && path.id && !/^test\d*$/.test(path.id);
    const label = !sameMeasure ? 'Part' : named ? 'Arm' : 'Condition';
    branch.append(node(label, path.condition, 'test-condition', named ? path.id : '', path.baseline));
    if (!sameMeasure) branch.append(arrow(), node('Measure', path.measure, 'test-measure'));
    branches.append(branch);
  }
  figure.append(branches);
  if (sameMeasure) figure.append(arrow(), node('Measure', diagram.paths[0].measure, 'test-measure'));
  return figure;
}

function tagLinks(card) {
  const list = el('ul', undefined, 'card-tags');
  for (const facet of filters.facets) {
    for (const value of filters.values(card, facet.id)) {
      const li = el('li');
      li.append(link(facet.label + ': ' + filters.label(facet.id, value),
        indexHref(filters.serialize(new Map([[facet.id, new Set([value])]])))));
      list.append(li);
    }
  }
  return list;
}

function showCard(card, project, query, back) {
  const view = document.querySelector('#reader');
  const record = el('div', undefined, 'record');
  record.append(el('p', project.title + ' · ' + card.date + (card.date_end ? ' to ' + card.date_end : ''), 'meta'), heading(card.title));
  const question = el('p', undefined, 'question');
  question.append(inline(card.question, card));
  record.append(question);
  if ((card.tags || []).length || card.status) record.append(tagLinks(card));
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
  const changed = el('p', undefined, 'meta changed');
  changed.append(link('Card history ↗', historyUrl(card)));
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    lastChanged(card).then(date => {
      if (date) changed.prepend('Last changed ' + date + ' · ');
    }).catch(() => {});
  }
  record.append(details, link('Open full source card ↗', sourceUrl(card).href, 'source'), link('Suggest a follow-up ↗', proposalUrl(card, query), 'proposal'), changed);
  view.replaceChildren(breadcrumb([[back ? 'Filtered cards' : 'Card index', indexHref(back)], ['Experiment card']]), record);
  return view;
}

// Each answer with the clients that gave it, in the order of the survey's Answers row.
function tally(survey) {
  const figure = el('figure', undefined, 'tally');
  figure.append(el('figcaption', 'Answers across ' + survey.clients.length + ' ' + (survey.unit || 'client') + 's'));
  const list = el('ul');
  for (const answer of survey.answers) {
    const rows = survey.clients.filter(row => row.answer === answer.name);
    const li = el('li');
    li.append(el('b', rows.length + ' of ' + survey.clients.length), el('strong', answer.name),
      el('span', answer.meaning, 'tally-meaning'), el('span', rows.map(row => row.client).join(' · '), 'tally-clients'));
    list.append(li);
  }
  figure.append(list);
  return figure;
}

function clientTable(survey) {
  const wrap = el('div', undefined, 'client-table');
  const table = el('table');
  const head = el('tr');
  for (const label of [survey.unit === 'server' ? 'Server' : 'Client', 'Answer', 'What it does', 'Evidence', 'Read at']) {
    const th = el('th', label);
    th.scope = 'col';
    head.append(th);
  }
  table.append(head);
  for (const row of survey.clients) {
    const tr = el('tr');
    const name = el('th', row.client);
    name.scope = 'row';
    tr.append(name, el('td', row.answer, 'answer'));
    for (const text of [row.does, row.evidence, row.read_at]) {
      const td = el('td');
      td.append(inline(text, survey));
      tr.append(td);
    }
    table.append(tr);
  }
  wrap.append(table);
  return wrap;
}

function showSurvey(survey, project, back) {
  const view = document.querySelector('#reader');
  const record = el('div', undefined, 'record survey');
  record.append(el('p', 'Survey · ' + project.title + ' · ' + survey.date, 'meta'), heading(survey.title));
  const question = el('p', undefined, 'question');
  question.append(inline(survey.question, survey));
  record.append(question, tagLinks(survey), tally(survey));
  if (survey.card.Context) {
    const p = el('p');
    p.append(inline(survey.card.Context, survey));
    record.append(el('h2', 'Decision context'), p);
  }
  for (const [label, lines] of [['Findings', survey.findings], ['Main limits', survey.limits]]) {
    if (!lines.length) continue;
    const list = el('ul');
    for (const line of lines) {
      const li = el('li');
      li.append(inline(line, survey));
      list.append(li);
    }
    record.append(el('h2', label), list);
  }
  record.append(el('h2', survey.unit === 'server' ? 'Server by server' : 'Client by client'), clientTable(survey));
  const details = el('details');
  const rows = el('dl');
  for (const key of ['Sample', 'Method', 'Versions', 'Kept current', 'Check', 'Sources']) {
    if (!survey.card[key]) continue;
    const dd = el('dd');
    dd.append(inline(survey.card[key], survey));
    rows.append(el('dt', key), dd);
  }
  details.append(el('summary', 'Sample, method and sources'), rows);
  const changed = el('p', undefined, 'meta changed');
  changed.append(link('Survey history ↗', historyUrl(survey)));
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    lastChanged(survey).then(date => {
      if (date) changed.prepend('Last changed ' + date + ' · ');
    }).catch(() => {});
  }
  record.append(details, link('Open full survey ↗', sourceUrl(survey).href, 'source'), changed);
  view.replaceChildren(breadcrumb([[back ? 'Filtered cards' : 'Card index', indexHref(back)], ['Survey']]), record);
  return view;
}

// The inbox on the wall: questions nobody has tested. They stay out of the card index and its search.
const IDEA_STATUS = { 'not-reviewed': 'Not reviewed yet', reviewed: 'Reviewed', planned: 'Planned', 'set-aside': 'Set aside' };

function showIdeas(ideas, notice) {
  const view = document.querySelector('#collection');
  const title = el('div', undefined, 'collection-title');
  title.append(el('p', 'Inbox', 'eyebrow'), heading('Untested ideas'));
  const list = el('ul', undefined, 'ideas');
  for (const idea of ideas) {
    const a = link('', '#/' + ['ideas', idea.project, idea.slug].map(encodeURIComponent).join('/'));
    a.append(el('span', IDEA_STATUS[idea.status] || idea.status, 'row-status idea-' + idea.status), el('strong', idea.title), el('span', idea.question));
    const li = el('li');
    li.append(a);
    list.append(li);
  }
  view.replaceChildren(breadcrumb([['Untested ideas']]), title);
  if (notice) view.append(el('p', notice));
  view.append(el('p', 'Questions nobody here has tested yet. Most have not been reviewed either. Pick one up, or tell us what is wrong with it.', 'lede'),
    ideas.length ? list : el('p', 'The inbox is empty.', 'result-count'),
    link('Suggest an idea ↗', proposalUrl(), 'proposal'));
  return view;
}

function showIdea(idea, project) {
  const view = document.querySelector('#reader');
  const record = el('div', undefined, 'record');
  record.append(el('p', 'Untested idea · ' + project.title + ' · ' + idea.date, 'meta'), heading(idea.title));
  if (idea.note) {
    const note = el('p', undefined, 'idea-note');
    note.append(inline(idea.note, idea));
    record.append(note);
  }
  const question = el('p', undefined, 'question');
  question.append(inline(idea.question, idea));
  const rows = el('dl', undefined, 'idea-rows');
  for (const [key, value] of [...Object.entries(idea.card).filter(([key]) => key !== 'Question'), ['Closest run', idea.closest]]) {
    const dd = el('dd');
    dd.append(inline(value, idea));
    rows.append(el('dt', key), dd);
  }
  record.append(question, rows, link('Comment on this idea ↗', proposalUrl(idea), 'source'), link('Open the file ↗', sourceUrl(idea).href, 'proposal'));
  view.replaceChildren(breadcrumb([['Untested ideas', '#/ideas'], ['Idea']]), record);
  return view;
}

// Run occasional mishaps while the room illustration is in view.
function setupMishaps(home) {
  const scene = home.querySelector('.room-art');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let remaining = [];
  let previous;
  let timer;
  let inView = false;

  function reset() {
    clearTimeout(timer);
    delete scene.dataset.mishap;
    if (home.hidden || document.hidden || !inView || reduced.matches) return;
    const delay = previous ? 18000 + Math.random() * 14000 : 1700 + Math.random() * 1500;
    timer = setTimeout(play, delay);
  }

  function play() {
    if (home.hidden || document.hidden || !inView || reduced.matches) return;
    if (!remaining.length) remaining = ['stamp', 'receipt', 'pencil'];
    const choices = remaining.filter(name => name !== previous);
    const next = choices[Math.floor(Math.random() * choices.length)];
    remaining = remaining.filter(name => name !== next);
    previous = next;
    scene.dataset.mishap = next;
    timer = setTimeout(reset, 3000);
  }

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting && entry.intersectionRatio >= 0.1;
      reset();
    }, { threshold: [0, 0.1] }).observe(scene);
  }
  document.addEventListener('visibilitychange', reset);
  reduced.addEventListener('change', reset);
  return reset;
}

function start() {
  const surveys = catalog.surveys || [];
  const cards = [...catalog.experiments, ...surveys].sort((a, b) =>
    b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  // Newest first, with the ones set aside at the end.
  const ideas = [...(catalog.ideas || [])].sort((a, b) =>
    (a.status === 'set-aside') - (b.status === 'set-aside') || b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  const projects = new Map(catalog.projects.map(project => [project.id, project]));
  const queries = new Map();
  document.querySelector('#context-entry').addEventListener('submit', event => {
    event.preventDefault();
    queries.set('index', document.querySelector('#decision').value);
    location.hash = '/index';
  });
  const home = document.querySelector('#home');
  const resetMishaps = setupMishaps(home);
  if (!cards.length && ideas.length) {
    home.querySelector('.directions').replaceChildren(
      'Start with the ', link('untested ideas in the inbox', '#/ideas'),
      '. No experiments or surveys are published yet.');
  }
  document.querySelector('#total').textContent = catalog.experiments.length + ' experiments / ' + surveys.length + ' surveys / ' + ideas.length + ' untested ideas / ' + projects.size + ' projects';
  // Recent experiments are ones that have run. Planned cards are in the index.
  const recent = cards.filter(card => card.status !== 'planned' && card.kind !== 'survey').slice(0, 3);
  renderRows(document.querySelector('#recent'), recent, '');
  document.querySelector('.latest').hidden = !recent.length;

  function route(moveFocus) {
    const [path, query = ''] = location.hash.replace(/^#\/?/, '').split('?');
    const parts = path.split('/');
    const [id, project, slug] = parts;
    const room = Object.hasOwn(rooms, id) ? rooms[id] : null;
    if (room && parts.length === 1) {
      location.replace(indexHref('topic=' + room.topic));
      return;
    }
    let view = home;
    if (id === 'ideas') {
      const idea = parts.length === 3 && ideas.find(e => e.project === project && e.slug === slug);
      view = idea ? showIdea(idea, projects.get(idea.project)) : showIdeas(ideas, parts.length > 1 ? 'This idea could not be found. Browse the others below.' : '');
    } else if (id) {
      const card = parts.length === 3 && (id === 'index' || room) && cards.find(e => e.project === project && e.slug === slug);
      // A card opened from the room keeps a link back to the filters it was found under.
      const back = room ? 'topic=' + room.topic : filters.serialize(filters.parse(query));
      if (card?.kind === 'survey') view = showSurvey(card, projects.get(card.project), back);
      else if (card) view = showCard(card, projects.get(card.project), queries.get('index'), back);
      else view = showCollection(cards, queries, filters.parse(query), id !== 'index' || parts.length > 1 ?
        'This room link could not be found. Browse the cards below.' : '');
    }
    for (const section of [home, document.querySelector('#collection'), document.querySelector('#reader')]) {
      section.hidden = section !== view;
    }
    resetMishaps();
    for (const [selector, active] of [['#room-nav', view === home], ['#index-nav', view !== home && id !== 'ideas']]) {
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
  // The hosted room shows only the cards marked published. A checkout opened from disk shows all of them.
  if (catalog && location.protocol !== 'file:') catalog = filters.published(catalog);
  if (catalog) start();
  else document.querySelector('#load-error').hidden = false;
}
openRoom();
