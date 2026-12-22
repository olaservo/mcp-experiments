import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import search from '../room/search.js'

const catalog = JSON.parse(readFileSync(new URL('../cards.json', import.meta.url), 'utf8'))
const round4 = '2026-12-06-task-event-streams-round-4'
const pr = 'https://github.com/modelcontextprotocol/core-primitives-wg/pull/8'

test('the built catalog gives URL and shorthand citations the same direct matches', () => {
  const matches = query => search.rank(catalog, query).map(({ card, reasons }) => {
    assert.equal(reasons[0].label, 'Cited in this experiment')
    return card.slug
  })
  const linked = matches(pr + '#discussion_r4803423115')
  assert.ok(linked.includes('2026-12-14-coroutines-with-guidance'))
  assert.ok(linked.includes('2026-12-14-task-handles-in-code'))
  assert.deepEqual(matches('core-primitives-wg#8'), linked)
  assert.deepEqual(matches('ModelContextProtocol/Core-Primitives-WG#8'), linked)
  assert.deepEqual(matches(pr.replace('/pull/', '/issues/')), linked)
  assert.deepEqual(matches('unrelated-repository#8'), [])
})

test('a bare repo name needs an unambiguous source and issue number', () => {
  const first = 'https://github.com/one/catalog/pull/7'
  const second = 'https://github.com/two/catalog/issues/7'
  const refs = search.threadReferences('catalog#7 one/catalog#7 ' + first + '#discussion_r9 ' + second)
  const resolve = search.threadResolver(refs)
  assert.deepEqual(resolve(['catalog#7', 'catalog#8']), [])
  assert.deepEqual(resolve(['one/catalog#7', first]), [first])
  assert.deepEqual(resolve(['two/catalog#7']), [second])
  const qualified = search.threadResolver(['org/shelf#9'])
  assert.deepEqual(qualified(['shelf#9']), ['https://github.com/org/shelf/issues/9'])
  assert.deepEqual(qualified(['shelf#10']), ['https://github.com/org/shelf/issues/10'])
  assert.deepEqual(search.threadReferences('A local #7 and https://example.org/wiki/catalog#7.'), [])
})

test('a discussion about tool text for tasks surfaces the run that changed that text', () => {
  const query = `A server can say in the tool description that a call may return a task. Does the model change the arguments it passes when the description says so, or does it keep asking the tool to detach?`
  const shortlist = search.rank(catalog, query).slice(0, 5)
  assert.ok(shortlist.some(({ card }) => card.slug === round4))
})

test('short technical searches still find the relevant comparisons', () => {
  assert.equal(search.rank(catalog, 'how many tools a search returns')[0].card.slug, '2026-11-26-search-limit')
  assert.equal(search.rank(catalog, 'detach vs stock fast-agent')[0].card.slug, '2026-12-07-task-event-streams-round-5')
})

test('a survey answers a question about one client and never counts as a test', () => {
  const survey = catalog.surveys.find(s => s.slug === '2026-12-22-resource-read-tools')
  const { coverage, matches } = search.evaluate(catalog, survey.question)
  assert.equal(matches[0].card, survey)
  assert.notEqual(coverage.status, 'reported_question')
  const [first] = search.rank(catalog, 'does goose have a read_resource tool')
  assert.equal(first.card, survey)
})
