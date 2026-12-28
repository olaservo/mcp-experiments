import assert from 'node:assert/strict'
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { stageRoom } from './site.mjs'

test('the hosted room has a published-only fallback and live links', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'room-test-'))
  t.after(() => rmSync(root, { recursive: true, force: true }))
  cpSync(new URL('../room/', import.meta.url), join(root, 'room'), { recursive: true })
  const catalog = {
    repo: 'olaservo/mcp-experiments', ref: 'main',
    projects: [{ id: 'garden' }, { id: 'kitchen' }],
    experiments: [{ project: 'garden', published: false }],
    surveys: [{ project: 'garden' }],
    ideas: [{ project: 'kitchen', published: true }],
  }
  const raw = path => `https://raw.githubusercontent.com/${catalog.repo}/main/${path}`
  const site = join(root, '.room-site')
  const read = path => readFileSync(join(site, path), 'utf8')
  stageRoom(root, catalog, raw)
  const html = read('experiments/index.html')
  assert.ok(html.includes(`href="${raw('cards.json')}"`))
  assert.ok(html.includes('href="llms.txt"'))
  assert.ok(html.includes(`href="https://github.com/${catalog.repo}"`))
  assert.equal(read('_redirects').trim(), `/experiments/llms.txt ${raw('llms.txt')} 302`)
  for (const [, file] of html.matchAll(/(?:src|href)="([\w.-]+\.(?:js|css))"/g)) {
    assert.ok(read('experiments/' + file).length)
  }
  const snapshot = read('experiments/catalog.js')
  assert.doesNotMatch(snapshot, /garden/)
  assert.match(snapshot, /kitchen/)

  catalog.ideas[0].published = false
  stageRoom(root, catalog, raw)
  assert.doesNotMatch(read('experiments/catalog.js'), /kitchen/)
  writeFileSync(join(site, 'experiments', 'stray.txt'), 'unexpected')
  assert.throws(() => stageRoom(root, catalog, raw), /Unexpected site asset/)
})
