import assert from 'node:assert/strict'
import test from 'node:test'
import search from '../room/search.js'

const ref = 'https://github.com/lab/vessels/pull/8'
function card(path, question, compared, result, extra = {}) {
  return {
    path, title: path, question, project: 'kitchen', date: '2025-01-01', threads: [],
    card: { Compared: compared, Measured: 'temperature after ten minutes' },
    results: [result], limits: [], ...extra
  }
}
const question = 'Does Glass retain heat longer than Steel?'
const heat = card('vessel heat', question, 'Glass and Steel vessels', 'Glass retained heat longer.')
const glaze = card('glaze', 'Does firing change glaze colour?', 'blue and green glaze', 'Blue darkened.', {
  threads: [ref], limits: ['The Porcelain comparison was proposed for later.']
})
const catalog = { projects: [{ id: 'kitchen', threads: [ref] }], experiments: [heat, glaze] }
const run = (q, cards) => search.evaluate(catalog, q, cards)

test('a recorded question needs a comparison, observed results and the named conditions', () => {
  assert.deepEqual(run(question).coverage.reportedPaths, [heat.path])
  for (const change of [{ results: [] }, { results: ['Planned'] }, { card: { Compared: 'Not recorded' } }]) {
    const altered = { ...heat, ...change }
    assert.deepEqual(search.evaluate({ ...catalog, experiments: [altered] }, question).coverage.reportedPaths, [])
  }
  const planned = card('planned', 'Compare Glass, Steel, and Porcelain?', 'Glass and Steel', 'Glass was warmer.')
  const assessment = search.evaluate({ ...catalog, experiments: [planned] }, planned.question)
  assert.equal(assessment.coverage.status, 'no_direct_test')
  assert.deepEqual(assessment.coverage.missingTerms, ['Porcelain'])
})

test('nearby measurements remain visible when a condition appears only in a limit', () => {
  const q = 'Compare Glass, Steel and Porcelain for heat retention?'
  const { coverage, matches } = run(q)
  assert.equal(coverage.status, 'no_direct_test')
  assert.deepEqual(coverage.missingTerms, ['Porcelain'])
  assert.equal(matches[0].card, heat)
  assert.ok(matches[0].reasons.some(reason => reason.terms?.length))
  assert.deepEqual(search.rank(catalog, q), matches)
})

test('an exact question outside the selected collection does not count', () => {
  assert.deepEqual(run(question, [glaze]).coverage.reportedPaths, [])
  assert.equal(run('unobtainium', [heat]).coverage.status, 'no_matches')
  assert.equal(run('glaze').coverage.status, 'topic_lookup')
})

test('separate studies cannot jointly verify an untested combination', () => {
  const copper = card('other vessel', 'How quickly does Copper cool?', 'Copper and clay', 'Copper cooled.')
  const { coverage } = search.evaluate({ ...catalog, experiments: [heat, copper] }, 'Compare Glass, Steel and Copper?')
  assert.equal(coverage.status, 'no_direct_test')
  assert.deepEqual(coverage.missingTerms, [])
})

test('paraphrases and changed quantities are never automatically certified', () => {
  assert.equal(run('Steel heat Glass longer retain?').coverage.status, 'possible_match')
  assert.deepEqual(run('Does Glass retain heat 20 days longer than Steel?').coverage.reportedPaths, [])
  assert.deepEqual(run('Does Glass never retain heat longer than Steel?').coverage.reportedPaths, [])
})

test('references alone establish provenance, and a reference alongside a question cannot displace evidence', () => {
  assert.equal(run('vessels#8').coverage.status, 'citation_lookup')
  assert.equal(run(ref).matches[0].card, glaze)
  const mixed = run(ref + ' Which vessels retain heat longer?')
  assert.equal(mixed.matches[0].card, heat)
  assert.deepEqual(mixed.coverage.reportedPaths, [])
})

test('a multi-sentence excerpt ranks identically when pasted on one line', () => {
  const q = 'Which vessel retains heat?\nWhat changes the colour of the glaze?'
  assert.deepEqual(run(q), run(q.replace('\n', ' ')))
})
