// Seeding, snapshots and resets for the real-execution tasks (tasks/real-tasks.json).
// The eval account holds nothing but eval state, so a reset deletes every resource of the six products.
import { Resolver } from 'node:dns'
import https from 'node:https'
import type { Cf } from './cf.js'

export interface SeedCall { method: string; path: string; body?: unknown; multipart?: boolean; as?: string; note?: string }
export interface Step { does: string; method: string; path: string; stated: boolean; multipart?: boolean; alternatives?: { method: string; path: string }[] }
export interface Check { method: string; path: string; body?: unknown; expect: string; soft?: boolean }
export interface Turn { user: string; steps: Step[]; answer: string[] | null }
/** A task is one user message (`task`, `steps`, `answer`) or, for kind 'multi', a conversation (`turns`). */
export interface Task {
  id: string; products: string[]; kind: 'single' | 'cross' | 'multi'; task?: string
  seed: SeedCall[]; steps?: Step[]; turns?: Turn[]; checks: Check[]; turnChecks?: Record<string, Check[]>
  answer?: string[] | null; cost: Record<string, number>; docs: string[]
}

/** The user messages of a task, in order. */
export const messagesOf = (task: Task): string[] => task.turns ? task.turns.map((t) => t.user) : [task.task!]
/** Every needed step of a task, in order across its turns. */
export const stepsOf = (task: Task): Step[] => task.turns ? task.turns.flatMap((t) => t.steps) : task.steps!

export type Refs = Record<string, any>

/** Reads `a.b[0].c` from refs. */
export function lookup(refs: Refs, expr: string): any {
  let v: any = refs
  for (const part of expr.match(/[^.[\]]+/g) ?? []) {
    if (v === undefined || v === null) throw new Error(`ref ${expr}: ${part} of undefined`)
    v = v[/^\d+$/.test(part) ? Number(part) : part]
  }
  if (v === undefined) throw new Error(`ref ${expr} is undefined`)
  return v
}

/** Replaces {$ref:x.y} in strings, recursively. A string that is only a ref takes the ref's value and type. */
export function resolve<T>(value: T, refs: Refs): T {
  if (typeof value === 'string') {
    const whole = value.match(/^\{\$ref:([^}]+)\}$/)
    if (whole) return lookup(refs, whole[1]!)
    return value.replace(/\{\$ref:([^}]+)\}/g, (_, expr) => String(lookup(refs, expr))) as T
  }
  if (Array.isArray(value)) return value.map((v) => resolve(v, refs)) as T
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, resolve(v, refs)])) as T
  return value
}

/** GETs `url`, resolving its host through 1.1.1.1. A new workers.dev name can stay cached as missing at the local resolver. */
function getStatus(url: string): Promise<number> {
  const resolver = new Resolver()
  resolver.setServers(['1.1.1.1'])
  // Node asks for every address ({ all: true }) when it may try more than one.
  const lookup = (host: string, opts: { all?: boolean }, cb: (err: Error | null, address: unknown, family?: number) => void) =>
    resolver.resolve4(host, (err, addrs = []) => opts?.all ? cb(err, addrs.map((address) => ({ address, family: 4 }))) : cb(err, addrs[0] ?? '', 4))
  return new Promise((done) => {
    const req = https.get(url, { lookup: lookup as never }, (res) => { res.resume(); done(res.statusCode ?? 0) })
    req.on('error', () => done(0))
    req.setTimeout(15000, () => { req.destroy(); done(0) })
  })
}

export async function seed(cf: Cf, task: Task, log: (s: string) => void = () => {}): Promise<Refs> {
  const refs: Refs = {}
  for (const call of task.seed) {
    if (call.method === 'FETCH') {
      // Calls a seeded Worker on workers.dev. A new script can take a while to answer there.
      const sub = (await cf.ok('GET', '/accounts/{account_id}/workers/subdomain')).result.subdomain
      const url = call.path.replace('{subdomain}', sub)
      let status = 0
      for (let i = 0; i < 24 && status !== 200; i++) {
        if (i) await new Promise((r) => setTimeout(r, 5000))
        status = await getStatus(url)
      }
      if (status !== 200) throw new Error(`seed FETCH ${url} -> ${status}`)
      if (call.as) refs[call.as] = (call as { value?: unknown }).value ?? true
      log(`seed FETCH ${url}`)
      continue
    }
    const path = resolve(call.path, refs)
    const body = resolve(call.body, refs)
    const j = await cf.ok(call.method, path, body, { multipart: call.multipart })
    if (call.as) refs[call.as] = j?.result ?? j
    if (call.method === 'POST' && /\/storage\/kv\/namespaces$/.test(path)) {
      // A new namespace can answer "namespace not found" to key operations for a while after its metadata reads fine.
      let status = 0
      for (let i = 0; i < 24 && status !== 200; i++) {
        if (i) await new Promise((r) => setTimeout(r, 5000))
        status = (await cf.call('GET', `${path}/${j.result.id}/keys`)).status
      }
      if (status !== 200) throw new Error(`seed: KV namespace ${j.result.id} keys -> ${status}`)
    }
    log(`seed ${call.method} ${path.replace(/^\/accounts\/\{account_id\}/, '')}${call.as ? ` as ${call.as}` : ''}`)
  }
  return refs
}

export interface Snapshot {
  scripts: string[]; kv: { id: string; title: string }[]; d1: { uuid: string; name: string }[]
  queues: { queue_id: string; queue_name: string }[]; widgets: { sitekey: string; name: string }[]
  doNamespaces: { id: string; class: string; script: string }[]
}

const A = '/accounts/{account_id}'

export async function snapshot(cf: Cf): Promise<Snapshot> {
  const [scripts, kv, d1, queues, widgets, dos] = await Promise.all([
    cf.ok('GET', `${A}/workers/scripts`).then((j) => j.result as any[]),
    cf.list(`${A}/storage/kv/namespaces`),
    cf.list(`${A}/d1/database`),
    cf.list(`${A}/queues`),
    cf.list(`${A}/challenges/widgets`),
    cf.ok('GET', `${A}/workers/durable_objects/namespaces`).then((j) => j.result as any[]),
  ])
  return {
    scripts: scripts.map((s) => s.id),
    kv: kv.map((n) => ({ id: n.id, title: n.title })),
    d1: d1.map((d) => ({ uuid: d.uuid, name: d.name })),
    queues: queues.map((q) => ({ queue_id: q.queue_id, queue_name: q.queue_name })),
    widgets: widgets.map((w) => ({ sitekey: w.sitekey, name: w.name })),
    doNamespaces: dos.map((n) => ({ id: n.id, class: n.class, script: n.script })),
  }
}

export const isEmpty = (s: Snapshot) => !s.scripts.length && !s.kv.length && !s.d1.length && !s.queues.length && !s.widgets.length && !s.doNamespaces.length

/** Deletes every resource of the six products. Queue consumers go first, then scripts (with their Durable Object namespaces). */
export async function reset(cf: Cf, log: (s: string) => void = () => {}): Promise<Snapshot> {
  await cf.verifyEvalAccount()
  const before = await snapshot(cf)
  for (const q of before.queues) {
    const consumers = await cf.list(`${A}/queues/${q.queue_id}/consumers`).catch(() => [])
    for (const c of consumers) await cf.ok('DELETE', `${A}/queues/${q.queue_id}/consumers/${c.consumer_id}`)
  }
  for (const s of before.scripts) await cf.ok('DELETE', `${A}/workers/scripts/${s}?force=true`)
  for (const q of before.queues) await cf.ok('DELETE', `${A}/queues/${q.queue_id}`)
  for (const n of before.kv) await cf.ok('DELETE', `${A}/storage/kv/namespaces/${n.id}`)
  for (const d of before.d1) await cf.ok('DELETE', `${A}/d1/database/${d.uuid}`)
  for (const w of before.widgets) await cf.ok('DELETE', `${A}/challenges/widgets/${w.sitekey}`)
  // Deletions can take a few seconds to show in the lists.
  let after = await snapshot(cf)
  for (let i = 0; i < 12 && !isEmpty(after); i++) {
    await new Promise((r) => setTimeout(r, 5000))
    after = await snapshot(cf)
  }
  log(`reset: deleted ${before.scripts.length} scripts, ${before.queues.length} queues, ${before.kv.length} KV, ${before.d1.length} D1, ${before.widgets.length} widgets`)
  if (!isEmpty(after)) throw new Error(`reset left: ${JSON.stringify(after)}`)
  return before
}
