// Writes the answer key for tasks/real-tasks.json: for each step, the catalog tools whose method and path template match
// the step's REST call or one of its alternatives. Run once, on the full catalog (npm run vendor:full), before any trial.
// Usage: tsx scripts/real-key.ts
import { readFileSync, writeFileSync } from 'node:fs'
import { forgeToolsByName } from '../src/catalog.js'
import { stepsOf, type Task } from './real/state.js'

const tasks = JSON.parse(readFileSync(new URL('../tasks/real-tasks.json', import.meta.url), 'utf8')) as Task[]
const tools = [...forgeToolsByName.values()]
if (tools.length < 3000) throw new Error(`catalog has ${tools.length} tools; run npm run vendor:full first`)

const segments = (path: string) => path.split('?')[0]!.split('/').filter(Boolean)
/** A template segment {x} matches any segment; a literal must match exactly. */
function matches(template: string, path: string): boolean {
  const t = segments(template), p = segments(path)
  return t.length === p.length && t.every((seg, i) => seg.startsWith('{') || p[i]!.startsWith('{') || seg === p[i])
}
/** Of the matching templates, prefer those with the most literal segments, so /secrets/{name} doesn't take /secrets. */
function toolsFor(method: string, path: string): string[] {
  const hits = tools.filter((t) => t.method === method && matches(t.path, path))
  const literals = (t: { path: string }) => segments(t.path).filter((s) => !s.startsWith('{')).length
  const best = Math.max(...hits.map(literals))
  return hits.filter((t) => literals(t) === best).map((t) => t.name)
}

// Tools that make the same change through another endpoint than the one the task writer named. Fixed before any trial.
const EQUIVALENT: Record<string, string[]> = {
  workers_secrets_update: ['workers_secrets_bulk'],
  workers_secrets_delete: ['workers_secrets_bulk'],
  workers_legacy_scripts_versions_list: ['workers_versions_list'],
}

const key = Object.fromEntries(tasks.map((task) => [task.id, stepsOf(task).map((step) => {
  const calls = [{ method: step.method, path: step.path }, ...(step.alternatives ?? [])]
  const direct = calls.flatMap((c) => toolsFor(c.method, c.path))
  const names = [...new Set([...direct, ...direct.flatMap((n) => EQUIVALENT[n] ?? [])])]
  if (!names.length) throw new Error(`${task.id}: no tool for ${step.method} ${step.path}`)
  return { does: step.does, stated: step.stated, tools: names }
})]))

writeFileSync(new URL('../tasks/real-key.json', import.meta.url), JSON.stringify(key, null, 1) + '\n')
for (const [id, steps] of Object.entries(key)) console.log(id, steps.map((s) => s.tools.join('|')).join('  ;  '))
