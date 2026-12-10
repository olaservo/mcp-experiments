import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import search from '../room/search.js'

const catalog = JSON.parse(readFileSync(new URL('../cards.json', import.meta.url), 'utf8'))
const round1 = '2026-12-05-task-event-streams-round-1'
const pr = 'https://github.com/modelcontextprotocol/ext-events/pull/2'

test('the built catalog gives URL and shorthand citations the same direct matches', () => {
  const matches = query => search.rank(catalog, query).map(({ card, reasons }) => {
    assert.equal(reasons[0].label, 'Cited in this experiment')
    return card.slug
  })
  const linked = matches(pr + '#discussion_r4803423115')
  assert.ok(linked.includes(round1))
  assert.ok(linked.includes('2026-12-05-task-event-streams-round-2'))
  assert.deepEqual(matches('ext-events#2'), linked)
  assert.deepEqual(matches('ModelContextProtocol/Ext-Events#2'), linked)
  assert.deepEqual(matches(pr.replace('/pull/', '/issues/')), linked)
  assert.deepEqual(matches('unrelated-repository#2'), [])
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

test('a discussion about choosing a stream surfaces the run that compared model choice', () => {
  const query = `I would like visibility into a running pipeline, so I can look up its progress. There may be nothing for my agent to do until it finishes.

Some jobs do produce an early result the agent should act on. Could descriptions help the model decide whether to subscribe to those events?`
  const shortlist = search.rank(catalog, query).slice(0, 5)
  assert.ok(shortlist.some(({ card }) => card.slug === round1))
  const position = slug => shortlist.findIndex(match => match.card.slug === slug)
  const blocking = position('2026-12-07-task-event-streams-round-5')
  if (blocking !== -1) assert.ok(position(round1) < blocking)
})

test('short technical searches still find the relevant comparisons', () => {
  assert.equal(search.rank(catalog, 'how many tools a search returns')[0].card.slug, '2026-11-26-search-limit')
  assert.equal(search.rank(catalog, 'detach vs stock fast-agent')[0].card.slug, '2026-12-07-task-event-streams-round-5')
})
