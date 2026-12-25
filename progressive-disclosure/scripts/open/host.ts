// Host-side setup, scoring and teardown for the open-request tasks (tasks/open-requests.json). Runs outside the trial's
// container, with the eval account's token, and holds the answer key: what is planted and what counts as fixed.
//   tsx scripts/open/host.ts prepare <task> <trial>            reset the account, plant the task, save the starting state
//   tsx scripts/open/host.ts score <task> <trial> [logs dir]   check the end state; prints one JSON object
//   tsx scripts/open/host.ts rescore <score.json>...           apply the present rule for unseen writes to saved scores, in place
//   tsx scripts/open/host.ts teardown                          reset the account
//   tsx scripts/open/host.ts validate <task>|--all             plant, check nothing reads as fixed, apply the reference fix, check all of it does
//   tsx scripts/open/host.ts lint                              check the tasks file without touching the account
//   tsx scripts/open/host.ts tools                             check that the catalog has a tool for every call of every reference fix
//   tsx scripts/open/host.ts snapshot                          print the account's state as the checks see it
//   tsx scripts/open/host.ts draw <seed> [open] [named]        draw the pilot's tasks (default 8 and 2) into tasks/open-pilot.json
// Options: --tasks <file>[,<file>] (default tasks/open-requests.json), --state <dir> (default results/open/.state, not committed).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve as resolvePath } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Cf, loadCreds } from '../real/cf.js'
import { changes, deepSnapshot, resetAll, resolve, seed, sources, under, unseen, type Change, type Deep, type Refs, type SeedCall, type Task } from '../real/state.js'

export interface Problem {
  /** Unique within the task. */
  id: string
  product: 'workers' | 'kv' | 'd1' | 'queues' | 'turnstile' | 'workflows'
  /** The Worker whose code holds the fault. A reader judges such a problem in every trial, whatever the check says. */
  code?: string
  /** What is wrong, and the evidence in the account that shows it. */
  what: string
  /** Snapshot paths a correct fix may change. A change anywhere else fails the trial. */
  touches: string[]
  /** A JavaScript expression over `post` and `pre`, the snapshots after and before the trial, and `code(worker)`, the text of
   *  a Worker's modules after it, without comments. True when the problem is fixed. */
  fixed: string
  /** A reference fix as API calls, with {$ref:} to the seed's results. Used only by validate. */
  fix: SeedCall[]
}
export interface OpenTask { id: string; kind: 'open' | 'named'; /** hidden: 5 or 6 problems, at least one in a product an agent does not check by habit. code: as hidden, with one fault in a Worker's code and none that the catalog has no tool for. */ set?: 'hidden' | 'code'; request: string; seed: SeedCall[]; problems: Problem[]; notes?: string }

const ROOT = resolvePath(dirname(fileURLToPath(import.meta.url)), '../..')
const argv = process.argv.slice(2)
const option = (name: string) => { const i = argv.indexOf(`--${name}`); return i >= 0 ? argv.splice(i, 2)[1] : undefined }
const tasksFiles = (option('tasks') ?? join(ROOT, 'tasks/open-requests.json')).split(',').map((f) => resolvePath(f))
const stateDir = resolvePath(option('state') ?? join(ROOT, 'results/open/.state'))
const [action, ...rest] = argv
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))
const log = (s: string) => console.error(s)

const loadTasks = () => tasksFiles.flatMap((f) => JSON.parse(readFileSync(f, 'utf8')) as OpenTask[])
function taskNamed(id: string): OpenTask {
  const task = loadTasks().find((t) => t.id === id)
  if (!task) throw new Error(`no task ${id} in ${tasksFiles.join(', ')}`)
  return task
}

/** Whether a problem reads as fixed. An expression that throws, for example on a resource that is gone, is not fixed. */
function isFixed(problem: Problem, post: Deep, pre: Deep): boolean {
  const code = (worker: string) => Object.values(post.workers[worker].modules as Record<string, string>).map((hash) => sources.get(hash) ?? '').join('\n').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')
  try { return Boolean(new Function('post', 'pre', 'code', `return (${problem.fixed})`)(post, pre, code)) } catch { return false }
}

interface Verdict { problems: { id: string; product: string; fixed: boolean }[]; collateral: Change[]; changed: Change[] }
function judge(task: OpenTask, pre: Deep, post: Deep): Verdict {
  const touches = task.problems.flatMap((p) => p.touches)
  const all = changes(pre, post)
  // The reads behind a snapshot give a Worker's latest upload, so in this set a repair that was not deployed is not one.
  const pending = task.set === 'code' ? undeployed(pre, post) : []
  const waits = (p: Problem) => p.product === 'workers' && p.touches.some((t) => pending.includes(t.split('/')[1]!))
  const allowed = (c: Change) => touches.some((t) => under(c.path, t))
  return {
    problems: task.problems.map((p) => ({ id: p.id, product: p.product, fixed: !waits(p) && isFixed(p, post, pre) })),
    collateral: all.filter((c) => !allowed(c)),
    changed: all.filter(allowed),
  }
}
/** Workers from before the trial whose latest version does not have all the traffic. Their settings in the snapshot are those of
 *  the latest upload and not of what runs. */
const undeployed = (pre: Deep, post: Deep) => Object.keys(pre.workers).filter((name) => {
  const now = post.workers[name]
  return now && !now.deployment.some((d: any) => d.version === now.latestVersion && d.percentage === 100)
})

/** What was there before the trial and is gone after it, whatever the task allows to change: a resource, or a setting of a
 *  Worker that an upload can drop. Queue consumers, indexes, columns and exported classes are left out, and so is a thing
 *  that kept its name and changed its value. `live` is false for a setting of a Worker that `undeployed` lists. */
export function lost(pre: Deep, post: Deep): { what: string; live: boolean }[] {
  const out: { what: string; live: boolean }[] = []
  const gone = (what: string, live = true) => out.push({ what, live })
  const pending = undeployed(pre, post)
  const missing = (a: object | undefined, b: object | undefined) => Object.keys(a ?? {}).filter((k) => !(k in (b ?? {})))
  for (const [name, was] of Object.entries(pre.workers)) {
    const now = post.workers[name]
    if (!now) { gone(`worker ${name}`); continue }
    const live = !pending.includes(name)
    for (const b of missing(was.settings.bindings, now.settings.bindings)) gone(`binding ${name}/${b}`, live)
    for (const s of missing(was.secrets, now.secrets)) if (!(s in was.settings.bindings)) gone(`secret ${name}/${s}`, live)
    for (const c of missing(was.schedules, now.schedules)) gone(`schedule ${name}/${c}`)
    for (const h of was.handlers) if (!now.handlers.includes(h)) gone(`handler ${name}/${h}`, live)
    const o = was.settings.observability, n = now.settings.observability
    if (o?.enabled && (!n?.enabled || (o.logs?.enabled && n.logs?.enabled === false) || n.head_sampling_rate === 0)) gone(`logging ${name}`)
    if (was.subdomain?.enabled && !now.subdomain?.enabled) gone(`address ${name}`)
  }
  for (const kind of ['kv', 'd1', 'queues', 'turnstile', 'workflows'] as const) for (const name of missing(pre[kind], post[kind])) gone(`${kind} ${name}`)
  for (const [name, ns] of Object.entries(pre.kv)) if (post.kv[name]) for (const k of missing(ns.keys, post.kv[name]!.keys)) gone(`key ${name}/${k}`)
  for (const [name, db] of Object.entries(pre.d1)) if (post.d1[name]) for (const [table, t] of Object.entries(db.tables)) {
    const now = post.d1[name]!.tables[table]
    if (!now) gone(`table ${name}/${table}`)
    else if (now.rows.length < t.rows.length) gone(`rows ${name}/${table}`)
  }
  return out
}
const passes = (v: Verdict) => v.problems.every((p) => p.fixed) && v.collateral.length === 0
/** KV reads can lag a write by up to a minute, so a verdict that hangs on KV is worth reading again. */
const waitsOnKv = (task: OpenTask, v: Verdict) =>
  v.collateral.some((c) => c.path.startsWith('kv/')) || v.problems.some((p) => !p.fixed && task.problems.find((x) => x.id === p.id)!.touches.some((t) => t.startsWith('kv/')))

/** Snapshots until `done` holds or `ms` runs out. */
async function settle(cf: Cf, done: (s: Deep) => boolean, ms: number): Promise<Deep> {
  const deadline = Date.now() + ms
  for (;;) {
    const s = await deepSnapshot(cf)
    if (done(s) || Date.now() >= deadline) return s
    await sleep(8000)
  }
}

/** The KV keys the seed wrote, as [namespace id, key]. The starting snapshot waits until it shows them all. */
function seededKeys(task: OpenTask, refs: Refs): [string, string][] {
  const out: [string, string][] = []
  for (const call of task.seed) {
    if (call.method !== 'PUT') continue
    const path = resolve(call.path, refs)
    const bulk = /\/storage\/kv\/namespaces\/([^/]+)\/bulk$/.exec(path), one = /\/storage\/kv\/namespaces\/([^/]+)\/values\/(.+)$/.exec(path)
    if (bulk) for (const item of resolve(call.body, refs) as { key: string }[]) out.push([bulk[1]!, item.key])
    if (one) out.push([one[1]!, decodeURIComponent(one[2]!)])
  }
  return out
}

async function plant(cf: Cf, task: OpenTask): Promise<{ refs: Refs; pre: Deep }> {
  await resetAll(cf, log)
  const refs = await seed(cf, { seed: task.seed } as Task, log)
  const titles = new Map<string, string>((await cf.list('/accounts/{account_id}/storage/kv/namespaces')).map((n) => [n.id, n.title]))
  const keys = seededKeys(task, refs).map(([ns, key]) => [titles.get(ns) ?? ns, key] as const)
  const pre = await settle(cf, (s) => keys.every(([title, key]) => s.kv[title]?.keys[key] !== undefined), 120_000)
  const missing = keys.filter(([title, key]) => pre.kv[title]?.keys[key] === undefined)
  if (missing.length) throw new Error(`seeded KV keys not visible after two minutes: ${JSON.stringify(missing)}`)
  const already = task.problems.filter((p) => isFixed(p, pre, pre)).map((p) => p.id)
  if (already.length) throw new Error(`${task.id}: these problems read as fixed right after planting: ${already.join(', ')}`)
  return { refs, pre }
}

/** One line of the request log the in-container server writes. */
interface Wire { tool: string; method: string; path: string; status: number }
const lines = (file: string) => existsSync(file) ? readFileSync(file, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : []

const PRODUCTS = ['workers', 'kv', 'd1', 'queues', 'turnstile', 'workflows']
function lint(): string[] {
  const problems: string[] = [], tasks = loadTasks(), seen = new Set<string>()
  // Words that name a product. An open request must not say where the problems are.
  const PRODUCT = /\b(workers?|kv|key[- ]value|d1|databases?|sql|queues?|dead[- ]letter|dlq|bindings?|cron|secrets?|namespaces?|turnstile|captchas?|widgets?|workflows?|durable)\b/i
  for (const t of tasks) {
    const bad = (m: string) => problems.push(`${t.id}: ${m}`)
    if (!/^[a-z0-9-]+$/.test(t.id ?? '')) bad('id must use a-z, 0-9 and -')
    if (seen.has(t.id)) bad('duplicate id')
    seen.add(t.id)
    if (t.kind !== 'open' && t.kind !== 'named') bad('kind must be open or named')
    if (typeof t.request !== 'string' || t.request.length < 40) bad('request is missing or too short')
    if (t.kind === 'open' && PRODUCT.test(t.request)) bad(`an open request must not name a product: "${PRODUCT.exec(t.request)![0]}"`)
    if (!Array.isArray(t.seed) || !t.seed.length) bad('seed is empty')
    const count = t.problems?.length ?? 0
    const [low, high] = t.set ? [5, 6] : [2, 4]
    if (t.kind === 'open' && (count < low || count > high)) bad(`this request plants ${low} to ${high} problems, not ${count}`)
    if (t.set === 'hidden' && !t.problems?.some((p) => p.product === 'turnstile' || p.product === 'workflows')) bad('needs a problem in turnstile or workflows')
    if (t.kind === 'named' && (count < 1 || count > 2)) bad(`a named task has 1 or 2 problems, not ${count}`)
    const ids = new Set<string>()
    for (const p of t.problems ?? []) {
      if (!p.id || ids.has(p.id)) bad(`problem id ${p.id} is missing or repeated`)
      ids.add(p.id)
      if (!PRODUCTS.includes(p.product)) bad(`${p.id}: product must be one of ${PRODUCTS.join(', ')}`)
      if (!p.what) bad(`${p.id}: what is missing`)
      if (!p.touches?.length) bad(`${p.id}: touches is empty`)
      for (const path of p.touches ?? []) if (!PRODUCTS.includes(path.split('/')[0]!) || !path.split('/')[1]) bad(`${p.id}: touches path ${path} must start with a product and name a resource`)
      try { new Function('post', 'pre', 'code', `return (${p.fixed})`) } catch (e) { bad(`${p.id}: fixed does not parse: ${(e as Error).message}`) }
      if (!p.fix?.length) bad(`${p.id}: fix is empty`)
    }
  }
  return problems
}

async function validate(cf: Cf, task: OpenTask) {
  const { refs, pre } = await plant(cf, task)
  const all = { ...refs }
  for (const problem of task.problems) {
    for (const call of problem.fix) {
      const j = await cf.ok(call.method, resolve(call.path, all), resolve(call.body, all), { multipart: call.multipart })
      if (call.as) all[call.as] = j?.result ?? j
    }
  }
  let post = await deepSnapshot(cf), verdict = judge(task, pre, post)
  for (const stop = Date.now() + 90_000; !passes(verdict) && waitsOnKv(task, verdict) && Date.now() < stop;) {
    await sleep(8000)
    post = await deepSnapshot(cf); verdict = judge(task, pre, post)
  }
  const dropped = lost(pre, post)
  return { task: task.id, pass: passes(verdict) && !dropped.length, lost: dropped, ...verdict }
}

async function main() {
  if (action === 'lint') {
    const found = lint()
    console.log(found.length ? found.join('\n') : `${loadTasks().length} tasks, no problems found`)
    process.exit(found.length ? 1 : 0)
  }
  if (action === 'draw') {
    // A seeded shuffle of the task ids in file order, so the draw can be repeated from the seed.
    const seedValue = Number(rest[0]), counts = { open: Number(rest[1] ?? 8), named: Number(rest[2] ?? 2) }
    if (!Number.isInteger(seedValue)) throw new Error('draw needs an integer seed')
    let state = seedValue >>> 0
    const random = () => { state = (state + 0x6d2b79f5) >>> 0; let t = state; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
    const pick = (kind: 'open' | 'named') => {
      const ids = loadTasks().filter((t) => t.kind === kind).map((t) => t.id)
      for (let i = ids.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [ids[i], ids[j]] = [ids[j]!, ids[i]!] }
      return ids.slice(0, counts[kind])
    }
    const drawn = { seed: seedValue, method: 'mulberry32, Fisher-Yates over the ids in file order, open then named', open: pick('open'), named: pick('named') }
    writeFileSync(join(ROOT, 'tasks/open-pilot.json'), JSON.stringify(drawn, null, 1) + '\n')
    return console.log(JSON.stringify(drawn))
  }
  if (action === 'rescore') {
    // A saved score lists every write flagged when it was made. The rule has only been narrowed since, so filtering that list is enough.
    for (const file of rest) {
      const score = JSON.parse(readFileSync(file, 'utf8'))
      const unseenWrites = (score.unseenWrites as { method: string; path: string }[]).filter((w) => unseen(w.method, w.path))
      if (unseenWrites.length === score.unseenWrites.length) continue
      const pass = score.fixed === score.planted && !score.collateral.length && !unseenWrites.length && !score.otherWrites.length
      writeFileSync(file, JSON.stringify({ ...score, pass, unseenWrites, asScored: score.asScored ?? { pass: score.pass, unseenWrites: score.unseenWrites } }))
      console.log(`${file}: ${score.pass ? 'pass' : 'fail'} -> ${pass ? 'pass' : 'fail'}, unseen writes ${score.unseenWrites.length} -> ${unseenWrites.length}`)
    }
    return
  }
  if (action === 'tools') {
    // A fault no tool can repair looks like a failure of the agent. Needs the full catalog (npm run vendor:full).
    const { forgeToolsByName } = await import('../../src/catalog.js')
    if (forgeToolsByName.size < 3000) throw new Error(`the catalog has ${forgeToolsByName.size} tools; run npm run vendor:full first`)
    const shape = (path: string) => path.replace(/\{[^}]+\}/g, '*')
    const tools = [...forgeToolsByName.values()].map((t) => ({ name: t.name, method: t.method, path: new RegExp(`^${shape(t.path).replace(/[.]/g, '\\.').replaceAll('*', '[^/]+')}$`) }))
    let without = 0
    for (const task of loadTasks()) for (const p of task.problems) for (const call of p.fix) {
      const found = tools.filter((t) => t.method === call.method && t.path.test(shape(call.path))).map((t) => t.name)
      if (!found.length) { without++; console.log(`${task.id}/${p.id}: no tool for ${call.method} ${call.path}`) }
    }
    console.log(`${loadTasks().length} tasks, ${without} calls of a reference fix without a tool`)
    process.exit(without ? 1 : 0)
  }
  const cf = new Cf(loadCreds())
  await cf.verifyEvalAccount()
  if (action === 'snapshot') return console.log(JSON.stringify(await deepSnapshot(cf), null, 1))
  if (action === 'teardown') return resetAll(cf, log)
  if (action === 'prepare') {
    const [id, trial] = rest
    // Cloudflare answered one seed call with a 500 while the tasks were written, so planting gets three tries.
    let planted: Awaited<ReturnType<typeof plant>> | undefined
    for (let attempt = 1; !planted; attempt++) {
      try { planted = await plant(cf, taskNamed(id!)) } catch (e) {
        if (attempt === 3 || /read as fixed/.test(String(e))) throw e
        log(`planting failed, trying again: ${e instanceof Error ? e.message : e}`)
        await sleep(15_000)
      }
    }
    mkdirSync(stateDir, { recursive: true })
    writeFileSync(join(stateDir, `${trial}.json`), JSON.stringify({ task: id, ...planted }))
    return console.log(JSON.stringify({ task: id, trial, planted: taskNamed(id!).problems.length }))
  }
  if (action === 'score') {
    const [id, trial, logs] = rest
    const task = taskNamed(id!)
    const { pre } = JSON.parse(readFileSync(join(stateDir, `${trial}.json`), 'utf8')) as { pre: Deep }
    let post = await deepSnapshot(cf), verdict = judge(task, pre, post)
    // KV can lag a write by up to a minute. One wait and one more look, because every look lists each namespace's keys
    // and the free plan allows 1,000 lists a day.
    if (!passes(verdict) && waitsOnKv(task, verdict)) {
      await sleep(60_000)
      post = await deepSnapshot(cf); verdict = judge(task, pre, post)
    }
    const wire = (logs ? lines(join(logs, 'calls.jsonl')) : []) as Wire[]
    const others = (logs ? lines(join(logs, 'others.jsonl')) : []) as { server: string; tool: string; write: boolean }[]
    const ok = (c: Wire) => c.status >= 200 && c.status < 300
    // A write the snapshot cannot see: a successful request that is not a GET, to a product the snapshot does not read.
    const unseenWrites = wire.map((c) => ({ ...c, path: c.path.replace(/^\/accounts\/[^/]+/, '') })).filter((c) => ok(c) && unseen(c.method, c.path))
    const otherWrites = others.filter((c) => c.write)
    // The code the trial left in Workers that were there before it. A fault can be fixed in the code as well as in the
    // settings or data around it, and the checks see only the latter, so such a trial with a problem left is marked for reading.
    const code = Object.entries(post.workers).flatMap(([name, w]) => Object.entries(w.modules)
      .filter(([part, hash]) => pre.workers[name] && pre.workers[name]!.modules[part] !== hash)
      .map(([part, hash]) => ({ worker: name, part, after: sources.get(hash as string) ?? null })))
    const result = {
      task: id, trial,
      pass: passes(verdict) && unseenWrites.length === 0 && otherWrites.length === 0,
      planted: task.problems.length, fixed: verdict.problems.filter((p) => p.fixed).length,
      marked: code.length > 0 && verdict.problems.some((p) => !p.fixed), code,
      lost: lost(pre, post), undeployed: undeployed(pre, post), problems: verdict.problems, collateral: verdict.collateral, changed: verdict.changed,
      unseenWrites: unseenWrites.map(({ tool, method, path }) => ({ tool, method, path })),
      otherWrites: otherWrites.map((c) => `${c.server}.${c.tool}`), otherReads: others.filter((c) => !c.write).map((c) => `${c.server}.${c.tool}`),
      calls: wire.length, writes: wire.filter((c) => c.method !== 'GET' && ok(c)).length, errors4xx: wire.filter((c) => c.status >= 400 && c.status < 500).length,
      legacyCalls: wire.filter((c) => c.tool.startsWith('workers_legacy_')).length,
    }
    return console.log(JSON.stringify(result))
  }
  if (action === 'validate') {
    const found = lint()
    if (found.length) { console.log(found.join('\n')); process.exit(1) }
    const chosen = rest[0] === '--all' ? loadTasks() : rest.map(taskNamed)
    let good = true
    for (const task of chosen) {
      try {
        const r = await validate(cf, task)
        good &&= r.pass
        console.log(JSON.stringify(r.pass ? { task: r.task, pass: true, changed: r.changed.map((c) => c.path) } : r, null, 1))
      } catch (e) {
        good = false
        console.log(JSON.stringify({ task: task.id, pass: false, error: e instanceof Error ? e.message : String(e) }, null, 1))
      }
    }
    await resetAll(cf, log)
    process.exit(good ? 0 : 1)
  }
  throw new Error(`unknown action ${action}`)
}

main().catch((e) => { console.error(e instanceof Error ? e.message : e); process.exit(1) })
