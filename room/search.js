// Shared by the browser and the agent CLI. Search runs entirely within the checkout.
const experimentSearch = (() => {
  const stop = new Set((
    'a about actually also am an and another any are as at be because been being both but by can could did do does ' +
    'each even for from get go going had has have how i if in into is it its just like many may me might more most ' +
    'much my need of on only or our out over perhaps probably really should so some something such than that the ' +
    'their them then there these they things this those through to up us use used using want was we well were what ' +
    'when where whether which while who will with would you your experiment experiments'
  ).split(' '));
  const threadUrl = /https?:\/\/(?:www\.)?github\.com\/[\w.-]+\/[\w.-]+\/(?:pull|issues|discussions)\/\d+\b/gi;
  const shorthand = /(?<![\w./#-])[\w-][\w.-]*(?:\/[\w.-]+)?#\d+\b/gi;
  const anyUrl = /https?:\/\/\S+/gi;

  function threadReferences(text) {
    const urls = (text.match(threadUrl) || []).map(url =>
      url.toLowerCase().replace(/^https?:\/\/(?:www\.)?/, 'https://'));
    const names = text.replace(anyUrl, ' ').toLowerCase().match(shorthand) || [];
    return [...new Set([...urls, ...names])];
  }

  // Resolve short names against the whole catalog so file order cannot change attribution.
  function threadResolver(references) {
    const urls = new Set();
    for (const ref of references) {
      if (ref.startsWith('https://')) urls.add(ref);
      else if (ref.includes('/')) urls.add('https://github.com/' + ref.replace('#', '/issues/'));
    }

    function canonical(url) {
      // GitHub accepts both /issues/N and /pull/N for a pull request.
      const pr = url.replace(/\/issues\/(\d+)$/, '/pull/$1');
      if (urls.has(pr)) return pr;
      const issue = url.replace(/\/pull\/(\d+)$/, '/issues/$1');
      return urls.has(issue) ? issue : url;
    }

    const repos = new Map();
    const aliases = new Map();
    function remember(map, key, target) {
      if (!map.has(key)) map.set(key, target);
      else if (map.get(key) !== target) map.set(key, null);
    }
    for (const url of urls) {
      const target = canonical(url);
      const [, owner, repo,, number] = new URL(target).pathname.split('/');
      const qualified = owner + '/' + repo;
      remember(repos, repo, qualified);
      remember(aliases, qualified + '#' + number, target);
    }

    function resolve(ref) {
      if (ref.startsWith('https://')) return canonical(ref);
      const [name, number] = ref.split('#');
      const repo = name.includes('/') ? name : repos.get(name);
      if (!repo) return null;
      const key = repo + '#' + number;
      return aliases.has(key) ? aliases.get(key) : 'https://github.com/' + repo + '/issues/' + number;
    }
    return refs => [...new Set(refs.map(resolve).filter(Boolean))];
  }
  const plain = text => text.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replaceAll('`', '');
  // Fold common plurals so a term has the same document frequency in either form.
  function words(text) {
    const normalized = text.toLowerCase().replace(/['’](?:d|ll|m|re|s|ve)\b/g, '');
    const tokens = normalized.match(/[\p{L}\p{N}]+/gu) || [];
    return tokens.filter(word => !stop.has(word)).map(word => {
      if (word.length > 4 && word.endsWith('ies')) return word.slice(0, -3) + 'y';
      if (word.length > 3 && word.endsWith('s') && !/(ss|us|is)$/.test(word)) return word.slice(0, -1);
      return word;
    });
  }
  // Use the experiment's design and observations for both retrieval and coverage.
  // A citation, an interpretation, or a limitation can retrieve a card but cannot establish a test.
  const designFields = ['Compared', 'Measured', 'Tasks and samples', 'Catalog', 'Models', 'Server and client'];
  // A survey can retrieve a question. Its labels are not design fields, so it never counts as a test.
  function surveyPassages(card) {
    return [
      ['Title', card.title, 3], ['Question', card.question, 4],
      ['Sample', card.card.Sample, 1], ['Answers', card.card.Answers, 2],
      ...card.findings.map(text => ['Finding', text, 2]),
      ...card.clients.map(row => [card.unit === 'server' ? 'Server' : 'Client', row.client + ': ' + row.answer + '. ' + row.does, 1.5]),
      ['Topic', card.card.Topic, 1], ['Context', card.card.Context, 1],
      ...card.limits.map(text => ['Limit', text, 0.75])
    ];
  }
  function passages(card) {
    return (card.kind === 'survey' ? surveyPassages(card) : [
      ['Title', card.title, 3], ['Question', card.question, 4],
      ...designFields.map(label => [label, card.card[label], label === 'Compared' || label === 'Measured' ? 3 : 1]),
      ...card.results.map(text => ['Result', text, 2]),
      ['Topic', card.card.Topic, 1], ['Context', card.card.Context, 1],
      ...card.limits.map(text => ['Limit', text, 0.75]),
      ['Project', card.project.replaceAll('-', ' ') + ' ' + card.date, 0.5]
    ]).filter(([, text]) => text).map(([label, text, weight]) => {
      const excerpt = plain(text);
      const tokens = words(excerpt);
      return { label, excerpt, weight, tokens, terms: new Set(tokens) };
    });
  }

  const evidenceField = label => label === 'Question' || label === 'Result' || designFields.includes(label);
  const entries = catalog => [...catalog.experiments, ...(catalog.surveys || [])];
  const normalizeQuestion = text => plain(text).toLowerCase().replace(/\s+/g, ' ').trim().replace(/[?.!]+$/, '').trim();
  const recorded = text => Boolean(text?.trim()) &&
    !/^(?:not (?:run|tested|measured|recorded)|no (?:results|data)|planned|tbd|n\/a)\b/i.test(text.trim());

  // Keep named conditions legible in a gap notice. An occurrence in background prose is
  // never used as a positive. Absence here is a statement about the indexed text only.
  function namedConditions(text) {
    const names = new Set();
    const add = value => {
      if (words(value).length) names.add(value);
    };
    const atom = '[\\p{L}\\p{N}][\\p{L}\\p{N}_-]*';
    const enumeration = new RegExp('\\b(' + atom + '(?:,\\s*' + atom + ')*,?\\s+(?:or|and|versus|vs\\.?)\\s+' + atom + ')\\b', 'giu');
    for (const match of text.matchAll(enumeration)) {
      const items = match[1].split(/,?\s+(?:or|and|versus|vs\.?)\s+|,\s*/i).filter(Boolean);
      if (items.length > 2 || items.every(item => /^[A-Z0-9]/.test(item))) items.forEach(add);
    }
    for (const match of text.matchAll(/`([^`\n]+)`/g)) add(match[1]);
    return [...names];
  }

  function evaluate(catalog, text, candidates = entries(catalog)) {
    const references = threadReferences(text);
    const resolve = threadResolver([...catalog.projects, ...entries(catalog)].flatMap(c => c.threads || []));
    const wanted = resolve(references);
    const query = text.replace(anyUrl, ' ').replace(shorthand, ' ').replace(/\s+/g, ' ').trim();
    const phrase = normalizeQuestion(query);
    const terms = [...new Set(words(query))];
    const documents = entries(catalog).map(card => ({ card, fields: passages(card) }));
    const allowed = new Set(candidates);
    const selected = documents.filter(doc => allowed.has(doc.card));

    // Robertson IDF keeps ubiquitous vocabulary from overwhelming specific evidence.
    const idf = new Map(terms.map(term => {
      const df = documents.filter(doc => doc.fields.some(f => f.terms.has(term))).length;
      return [term, Math.log1p((documents.length - df + 0.5) / (df + 0.5))];
    }));
    const sentences = query.split(/(?<=[.!?])\s+/u).filter(s => words(s).length);
    const clauses = sentences.length ? sentences.map(s => [...new Set(words(s))]) : [terms];
    const results = [];
    const conditions = namedConditions(query);
    const observedVocabulary = new Set();
    let jointConditions = false;
    let possible = false;
    const reported = [];
    for (const { card, fields } of selected) {
      const studyTerms = new Set(fields.filter(f => evidenceField(f.label)).flatMap(f => f.tokens));
      const observed = new Set(fields.filter(f => evidenceField(f.label) && f.label !== 'Question' && recorded(f.excerpt)).flatMap(f => f.tokens));
      for (const term of observed) observedVocabulary.add(term);
      const coversConditions = conditions.every(name => words(name).every(term => observed.has(term)));
      if (coversConditions) jointConditions = true;
      const project = catalog.projects.find(p => p.id === card.project);
      const direct = resolve(card.threads || []).find(url => wanted.includes(url));
      const background = resolve(project?.threads || []).find(url => wanted.includes(url));

      // A positive requires the study's own question, a comparison and an observed result.
      // Keep word order, quantities and negation when verifying the question.
      const verified = card.kind !== 'survey' && phrase && normalizeQuestion(card.question || '') === phrase && coversConditions &&
        terms.some(term => observed.has(term)) && recorded(card.card.Compared) && card.results.some(recorded);
      if (verified) reported.push(card.path);
      if (terms.length > 1 && terms.every(term => studyTerms.has(term))) possible = true;

      const strongest = new Map();
      let best;
      let bestEvidence;
      const aspectScores = clauses.map(() => 0);
      for (const field of fields) {
        const matched = terms.filter(term => field.terms.has(term));
        if (!matched.length) continue;
        const lengthNorm = Math.sqrt(1 + field.tokens.length / 40);
        const weight = field.weight / lengthNorm;
        let strength = 0;
        for (const term of matched) {
          const value = idf.get(term) * weight;
          strongest.set(term, Math.max(strongest.get(term) || 0, value));
          strength += value;
        }
        if (terms.length > 1 && field.excerpt.toLowerCase().includes(phrase)) strength += field.weight * 2;
        const hit = { field, matched, strength };
        if (!best || strength > best.strength) best = hit;
        if (field.label !== 'Question' && evidenceField(field.label) && recorded(field.excerpt) &&
            (!bestEvidence || strength > bestEvidence.strength)) bestEvidence = hit;
        for (const [i, clause] of clauses.entries()) {
          const hits = clause.filter(term => field.terms.has(term));
          const value = hits.reduce((sum, term) => sum + idf.get(term), 0);
          aspectScores[i] = Math.max(aspectScores[i], weight * value * hits.length / clause.length);
        }
      }
      if (!best && !direct && !background && !verified) continue;
      const reasons = [];
      if (direct) reasons.push({ label: 'Cited in this experiment', text: direct });
      else if (background) reasons.push({ label: 'Linked by the project README', text: background });
      if (best) reasons.push({ label: best.field.label, text: best.field.excerpt, terms: best.matched });
      if (bestEvidence && bestEvidence !== best) {
        reasons.push({ label: bestEvidence.field.label, text: bestEvidence.field.excerpt, terms: bestEvidence.matched });
      }
      const score = [...strongest.values()].reduce((a, b) => a + b, 0) + (best?.strength || 0);
      const tier = verified ? 4 : !terms.length && direct ? 3 : best ? 2 : 1;
      results.push({ card, tier, score, reasons, aspectScores });
    }
    results.sort((a,b) => b.tier - a.tier || b.score - a.score ||
      b.card.date.localeCompare(a.card.date) || a.card.title.localeCompare(b.card.title));

    // For a multi-part discussion, progressively discount aspects already served on
    // the shortlist. Keep citation tiers intact and use the same ordering in --all.
    if (clauses.length > 1 && results.length > 1) {
      const bestAspect = clauses.map((_, i) => results.reduce((max, r) => Math.max(max, r.aspectScores[i]), 0));
      const served = clauses.map(() => 0);
      const bestScore = results.reduce((max, r) => Math.max(max, r.score), 0) || 1;
      for (let slot = 0; slot < Math.min(5, results.length); slot++) {
        let chosen = slot;
        let highest = -Infinity;
        for (let j = slot; j < results.length && results[j].tier === results[slot].tier; j++) {
          const r = results[j];
          const novelty = r.aspectScores.reduce((sum, value, i) =>
            sum + value / (bestAspect[i] || 1) / (1 + served[i]), 0) / clauses.length;
          const merit = r.score / bestScore + novelty;
          if (merit > highest) { highest = merit; chosen = j; }
        }
        const [pick] = results.splice(chosen, 1);
        results.splice(slot, 0, pick);
        pick.aspectScores.forEach((value, i) => { served[i] += value / (bestAspect[i] || 1); });
      }
    }

    const missing = conditions.filter(name => words(name).some(t => !observedVocabulary.has(t)));
    let status, message;
    if (!terms.length && references.length) {
      status = 'citation_lookup';
      message = 'Citation lookup. Add the decision text to check what the experiments tested.';
    } else if (reported.length) {
      status = 'reported_question';
      message = 'A card reports a comparison and results for this recorded question.';
    } else if (!results.length) {
      status = 'no_matches';
      message = 'No matching experiment found in this selection.';
    } else if (missing.length) {
      status = 'no_direct_test';
      message = 'No direct test found in these cards. The indexed setup and results do not mention ' + missing.slice(0, 6).join(', ') + '. Showing the closest evidence.';
    } else if (conditions.length > 1 && !jointConditions) {
      status = 'no_direct_test';
      message = 'No single card records all the named conditions in its setup or results. Showing the closest evidence.';
    } else if (terms.length === 1) {
      status = 'topic_lookup';
      message = 'Topic matches. Enter a comparison to check the evidence.';
    } else if (possible) {
      status = 'possible_match';
      message = 'Direct test unverified. One card mentions all search terms. Check its comparison and limits.';
    } else {
      status = 'closest_only';
      message = 'No card was verified as testing the full question. Showing the closest evidence.';
    }
    return {
      coverage: { status, message, missingTerms: missing, reportedPaths: reported },
      matches: results.map(({ aspectScores, ...match }) => match)
    };
  }

  function rank(catalog, text, candidates) {
    return evaluate(catalog, text, candidates).matches;
  }
  return { rank, evaluate, threadReferences, threadResolver };
})();
if (typeof module !== 'undefined' && module.exports) module.exports = experimentSearch;
