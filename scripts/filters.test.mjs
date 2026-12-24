import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import filters from '../room/filters.js'

const catalog = JSON.parse(readFileSync(new URL('../cards.json', import.meta.url), 'utf8'))
const cards = catalog.experiments
const slugs = (list) => list.map((card) => card.slug).sort()
const tagged = (tag) => slugs(cards.filter((card) => card.tags.includes(tag)))

test('every card has one topic tag and its status in the index', () => {
  for (const card of cards) {
    assert.equal(filters.values(card, 'topic').length, 1, card.slug)
    assert.ok(card.status, card.slug)
    assert.ok(!card.tags.includes('experiment-card'), card.slug)
  }
})

test('the hosted room shows only published cards and the projects that have one', () => {
  for (const card of [...cards, ...catalog.surveys]) assert.equal(typeof card.published, 'boolean', card.slug)
  const card = (slug, project, published) => ({ slug, project, published })
  const sample = {
    ref: 'main', projects: [{ id: 'kitchen' }, { id: 'garden' }],
    experiments: [card('kettle', 'kitchen', true), card('spade', 'garden', false), card('unflagged', 'garden')]
  }
  const shown = filters.published(sample)
  assert.deepEqual(slugs(shown.experiments), ['kettle'])
  assert.deepEqual(shown.projects, [{ id: 'kitchen' }])
  assert.equal(shown.ref, 'main')
  assert.deepEqual(filters.published({ ...sample, experiments: [] }).projects, [])
})

test('values within a facet widen and facets narrow', () => {
  const either = filters.parse('extension=skills,tasks')
  assert.deepEqual(slugs(filters.apply(cards, either)), [...new Set([...tagged('extension/skills'), ...tagged('extension/tasks')])].sort())
  const both = filters.parse('extension=skills&harness=fast-agent')
  assert.deepEqual(slugs(filters.apply(cards, both)),
    tagged('extension/skills').filter((slug) => tagged('harness/fast-agent').includes(slug)))
})

test('a count is what the list would show after clicking that value', () => {
  const state = filters.parse('harness=fast-agent&model=haiku-5-5')
  for (const facet of filters.facets) {
    for (const option of filters.options(cards, state, facet.id)) {
      const chosen = new Map(state)
      chosen.set(facet.id, new Set([option.value]))
      assert.equal(option.count, filters.apply(cards, chosen).length, facet.id + ' ' + option.value)
    }
  }
})

test('addresses round-trip and drop what they cannot use', () => {
  const state = filters.toggle(filters.toggle(filters.parse(''), 'model', 'opus-5-5'), 'topic', 'tool-discovery')
  assert.equal(filters.serialize(state), 'topic=tool-discovery&model=opus-5-5')
  assert.equal(filters.serialize(filters.parse('model=opus-5-5,haiku-5-5&colour=red&status=')), 'model=haiku-5-5,opus-5-5')
  assert.equal(filters.serialize(filters.toggle(state, 'model', 'opus-5-5')), 'topic=tool-discovery')
})

test('the programmatic tool calling filter lists the cards tagged mode/ptc', () => {
  const [option] = filters.options(cards, new Map(), 'mode')
  assert.deepEqual(option, { value: 'ptc', count: tagged('mode/ptc').length, label: 'Programmatic tool calling' })
  assert.deepEqual(slugs(filters.apply(cards, filters.parse('mode=ptc'))), tagged('mode/ptc'))
})

test('model tags read back with their dots', () => {
  const label = (value) => filters.label('model', value)
  assert.equal(label('haiku-5-5'), 'haiku-5.5')
  assert.equal(label('deepseek-v4-1-flash'), 'deepseek-v4.1-flash')
  assert.equal(label('qwen3-6-35b-a3b'), 'qwen3.6-35b-a3b')
  assert.equal(label('qwen3-14b'), 'qwen3-14b')
  assert.equal(label('qwen4-35b-a3b'), 'qwen4-35b-a3b')
  assert.equal(label('gemma-4-26b'), 'gemma-4-26b')
  assert.equal(filters.label('status', 'not-reviewed'), 'Not reviewed')
  assert.equal(filters.label('topic', 'tasks-and-events'), 'Tasks and events')
})

test('the type filter separates surveys from experiments', () => {
  const all = [...cards, ...catalog.surveys]
  assert.deepEqual(slugs(filters.apply(all, filters.parse('kind=survey'))), slugs(catalog.surveys))
  assert.deepEqual(slugs(filters.apply(all, filters.parse('kind=experiment'))), slugs(cards))
})

test('ideas keep their own list, and only published ones are shown', () => {
  assert.ok(catalog.ideas.length)
  const paths = new Set([...cards, ...catalog.surveys].map((card) => card.path))
  for (const idea of catalog.ideas) assert.ok(!paths.has(idea.path), idea.path)
  const [first, ...rest] = catalog.ideas
  const shown = filters.published({ ...catalog, experiments: [], surveys: [], ideas: [{ ...first, published: true }, ...rest.map((idea) => ({ ...idea, published: false }))] })
  assert.deepEqual(shown.ideas.map((idea) => idea.slug), [first.slug])
  assert.deepEqual(shown.projects.map((project) => project.id), [first.project])
  // A card index written before there were ideas.
  assert.deepEqual(filters.published({ ...catalog, ideas: undefined }).ideas, [])
})
