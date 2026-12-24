// Tag filters for the room. Shared by the browser and the tests.
// Values from one facet widen the list (any of them). Facets narrow it (all of them).
const experimentFilters = (() => {
  const facets = [
    { id: 'topic', label: 'Topic' },
    { id: 'kind', label: 'Type' },
    { id: 'extension', label: 'Extension' },
    { id: 'harness', label: 'Harness' },
    { id: 'method', label: 'Method' },
    { id: 'mode', label: 'Mode' },
    { id: 'model', label: 'Model' },
    { id: 'status', label: 'Status' }
  ];
  const ids = facets.map(facet => facet.id);

  function values(card, facet) {
    if (facet === 'status') return card.status ? [card.status] : [];
    // A survey says so in the catalog. Every other entry is an experiment.
    if (facet === 'kind') return [card.kind || 'experiment'];
    const prefix = facet + '/';
    return (card.tags || []).filter(tag => tag.startsWith(prefix)).map(tag => tag.slice(prefix.length));
  }

  // "topic=tool-discovery&model=haiku-5-5,opus-5-5". Unknown facets and empty values are dropped.
  function parse(query) {
    const state = new Map();
    for (const [key, list] of new URLSearchParams(query || '')) {
      if (!ids.includes(key)) continue;
      const chosen = state.get(key) || new Set();
      for (const value of list.split(',')) if (value) chosen.add(value);
      if (chosen.size) state.set(key, chosen);
    }
    return state;
  }

  function serialize(state) {
    const parts = [];
    for (const id of ids) {
      const chosen = state.get(id);
      if (chosen && chosen.size) parts.push(id + '=' + [...chosen].sort().map(encodeURIComponent).join(','));
    }
    return parts.join('&');
  }

  function toggle(state, facet, value) {
    const next = new Map([...state].map(([id, chosen]) => [id, new Set(chosen)]));
    const chosen = next.get(facet) || new Set();
    if (chosen.has(value)) chosen.delete(value);
    else chosen.add(value);
    if (chosen.size) next.set(facet, chosen);
    else next.delete(facet);
    return next;
  }

  function matches(card, state, skip) {
    for (const [facet, chosen] of state) {
      if (facet === skip) continue;
      if (!values(card, facet).some(value => chosen.has(value))) return false;
    }
    return true;
  }

  function apply(cards, state) {
    return cards.filter(card => matches(card, state));
  }

  // Each value of a facet, with the number of cards it would show given the other facets' choices.
  // Values already chosen stay listed when their count is 0.
  function options(cards, state, facet) {
    const counts = new Map();
    for (const card of cards) {
      const own = values(card, facet);
      for (const value of own) if (!counts.has(value)) counts.set(value, 0);
      if (!matches(card, state, facet)) continue;
      for (const value of own) counts.set(value, counts.get(value) + 1);
    }
    for (const value of state.get(facet) || []) if (!counts.has(value)) counts.set(value, 0);
    return [...counts].map(([value, count]) => ({ value, count, label: label(facet, value) }))
      .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  }

  // Tags cannot hold dots, so haiku-5-5 is shown as haiku-5.5 and qwen3-6-35b-a3b as qwen3.6-35b-a3b.
  function label(facet, value) {
    if (facet === 'model') return value.replace(/(\d)-(\d)(?=-|$)/g, '$1.$2');
    if (facet === 'mode' && value === 'ptc') return 'Programmatic tool calling';
    if (['topic', 'status', 'kind', 'method'].includes(facet)) {
      const words = value.replace(/-/g, ' ');
      return words.charAt(0).toUpperCase() + words.slice(1);
    }
    return value;
  }

  // The catalog a hosted room shows: published cards, and the projects that have one.
  function published(catalog) {
    const only = (cards) => (cards || []).filter(card => card.published === true);
    const experiments = only(catalog.experiments);
    const surveys = only(catalog.surveys);
    const ideas = only(catalog.ideas);
    const projects = new Set([...experiments, ...surveys, ...ideas].map(card => card.project));
    return { ...catalog, experiments, surveys, ideas, projects: catalog.projects.filter(project => projects.has(project.id)) };
  }

  return { published, facets, values, parse, serialize, toggle, apply, options, label };
})();
if (typeof module !== 'undefined' && module.exports) module.exports = experimentFilters;
