// Seeding, snapshots and resets for the real-execution tasks (tasks/real-tasks.json) and the open-request tasks.
// The eval account holds nothing but eval state, so a reset deletes every resource of the six products.
import { createHash } from 'node:crypto'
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

// ---- The account's state by name, for the open-request tasks (scripts/open) --------------------
// A tree of plain values keyed by resource name, with IDs, dates and tokens left out, so two snapshots can be compared
// and a path such as kv/site-config/keys/banner names the same thing in every trial.

export interface Deep {
  workers: Record<string, any>; kv: Record<string, { keys: Record<string, string> }>
  d1: Record<string, { tables: Record<string, { sql: string; rows: unknown[] }>; other: Record<string, string> }>
  queues: Record<string, { settings: any; consumers: Record<string, any> }>
  turnstile: Record<string, any>; durableObjects: Record<string, any>
  aiGateways: Record<string, any>; workflows: Record<string, any>; tunnels: Record<string, any>; workerDomains: Record<string, any>
  account: any
}

/** The products a snapshot reads. A write the request log shows under any other path is outside what a snapshot can see. */
export const COVERED = ['/workers/scripts', '/workers/subdomain', '/workers/account-settings', '/workers/domains', '/workers/durable_objects',
  '/storage/kv', '/d1/database', '/queues', '/challenges/widgets', '/ai-gateway', '/workflows', '/cfd_tunnel']

/** Whether a request may have changed something a snapshot does not read. `path` starts after the account.
 *  /workers/workers is the newer API for the same scripts, versions and settings, except previews. Telemetry queries are POSTs that only read. */
export function unseen(method: string, path: string): boolean {
  if (method === 'GET' || COVERED.some((p) => path.startsWith(p))) return false
  if (/^\/workers\/workers(\/|$)/.test(path)) return /^\/workers\/workers\/[^/]+\/previews/.test(path)
  return !/^\/workers\/observability\/telemetry\/(query|keys|values)$/.test(path)
}

/** The text behind each module hash this process has read. A snapshot holds only the hashes. */
export const sources = new Map<string, string>()

const short = (s: string) => createHash('sha256').update(s).digest('hex').slice(0, 16)
const authed = (cf: Cf, path: string) => fetch(cf.url(path), { headers: { authorization: `Bearer ${cf.creds.token}` } })

/** Every key of a namespace. The keys list pages by cursor. */
async function kvKeys(cf: Cf, id: string): Promise<string[]> {
  const out: string[] = []
  for (let cursor = ''; ;) {
    const j = await cf.ok('GET', `${A}/storage/kv/namespaces/${id}/keys?limit=1000${cursor && `&cursor=${cursor}`}`)
    out.push(...(j.result as any[]).map((k) => k.name as string))
    cursor = j.result_info?.cursor ?? ''
    if (!cursor) return out
  }
}

async function worker(cf: Cf, name: string, listed: any, names: { kv: Map<string, string>; d1: Map<string, string> }) {
  const base = `${A}/workers/scripts/${name}`
  const [settings, schedules, secrets, subdomain, deployments, versions, content] = await Promise.all([
    cf.ok('GET', `${base}/settings`).then((j) => j.result),
    cf.ok('GET', `${base}/schedules`).then((j) => j.result.schedules as any[]),
    cf.ok('GET', `${base}/secrets`).then((j) => j.result as any[]),
    cf.call('GET', `${base}/subdomain`).then((r) => r.json?.result ?? null),
    cf.ok('GET', `${base}/deployments`).then((j) => j.result.deployments as any[]),
    cf.ok('GET', `${base}/versions`).then((j) => j.result.items as any[]),
    authed(cf, `${base}/content/v2`).then((r) => r.ok ? r.formData() : undefined).catch(() => undefined),
  ])
  const { bindings = [], annotations: _dropped, ...rest } = settings
  const number = new Map(versions.map((v) => [v.id, v.number]))
  const modules: Record<string, string> = {}
  for (const [part, value] of content ?? []) {
    const text = typeof value === 'string' ? value : await value.text()
    modules[part] = short(text)
    sources.set(modules[part]!, text)
  }
  return {
    settings: {
      ...rest,
      bindings: Object.fromEntries((bindings as any[]).map(({ name: binding, ...b }) => {
        if (b.type === 'kv_namespace') return [binding, { type: b.type, namespace: names.kv.get(b.namespace_id) ?? `unknown:${b.namespace_id}` }]
        if (b.type === 'd1') return [binding, { type: b.type, database: names.d1.get(b.id ?? b.database_id) ?? `unknown:${b.id ?? b.database_id}` }]
        if (b.type === 'durable_object_namespace') return [binding, { type: b.type, class_name: b.class_name, script_name: b.script_name ?? name }]
        return [binding, b]
      })),
    },
    handlers: listed.handlers ?? [], routes: listed.routes ?? null,
    schedules: Object.fromEntries(schedules.map((s) => [s.cron, true])),
    secrets: Object.fromEntries(secrets.map((s) => [s.name, s.type])),
    subdomain,
    // The live deployment by version number. A new upload or deployment changes it.
    deployment: (deployments[0]?.versions ?? []).map((v: any) => ({ version: number.get(v.version_id) ?? v.version_id, percentage: v.percentage })),
    latestVersion: Math.max(0, ...versions.map((v) => v.number as number)),
    modules,
  }
}

export async function deepSnapshot(cf: Cf): Promise<Deep> {
  const lists = await Promise.all([
    cf.ok('GET', `${A}/workers/scripts`).then((j) => j.result as any[]),
    cf.list(`${A}/storage/kv/namespaces`), cf.list(`${A}/d1/database`), cf.list(`${A}/queues`), cf.list(`${A}/challenges/widgets`),
    cf.ok('GET', `${A}/workers/durable_objects/namespaces`).then((j) => j.result as any[]),
    cf.list(`${A}/ai-gateway/gateways`), cf.list(`${A}/workflows`), cf.list(`${A}/cfd_tunnel?is_deleted=false`), cf.list(`${A}/workers/domains`),
    cf.ok('GET', `${A}/workers/account-settings`).then((j) => j.result), cf.ok('GET', `${A}/workers/subdomain`).then((j) => j.result),
  ])
  const [scripts, kv, d1, queues, widgets, dos, gateways, workflows, tunnels, domains, accountSettings, subdomain] = lists
  const names = { kv: new Map<string, string>(kv.map((n) => [n.id, n.title])), d1: new Map<string, string>(d1.map((d) => [d.uuid, d.name])) }
  const entries = async <T>(items: any[], key: (x: any) => string, value: (x: any) => Promise<T> | T) =>
    Object.fromEntries(await Promise.all(items.map(async (x) => [key(x), await value(x)] as const)))
  const sql = (db: string, q: string) => cf.ok('POST', `${A}/d1/database/${db}/query`, { sql: q }).then((j) => j.result[0].results as any[])
  return {
    workers: await entries(scripts, (s) => s.id, (s) => worker(cf, s.id, s, names)),
    kv: await entries(kv, (n) => n.title, async (n) => {
      const keys = (await kvKeys(cf, n.id)).slice(0, 200)
      return { keys: await entries(keys, (k) => k, (k) => cf.call('GET', `${A}/storage/kv/namespaces/${n.id}/values/${encodeURIComponent(k)}`).then((r) => r.status === 200 ? r.text : `status ${r.status}`)) }
    }),
    d1: await entries(d1, (d) => d.name, async (d) => {
      const objects = await sql(d.uuid, "SELECT name, type, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf_%' ORDER BY name")
      const tables = objects.filter((o) => o.type === 'table')
      return {
        tables: await entries(tables, (t) => t.name, async (t) => ({ sql: t.sql as string, rows: await sql(d.uuid, `SELECT * FROM "${t.name}" LIMIT 500`) })),
        other: Object.fromEntries(objects.filter((o) => o.type !== 'table').map((o) => [o.name, o.sql ?? o.type])),
      }
    }),
    queues: await entries(queues, (q) => q.queue_name, async (q) => {
      const consumers = await cf.list(`${A}/queues/${q.queue_id}/consumers`).catch(() => [])
      return {
        settings: q.settings ?? {},
        consumers: Object.fromEntries(consumers.map((c) => {
          const script = c.script ?? c.script_name
          return [script ? `${c.type}:${script}` : c.type, { type: c.type, script: script ?? null, dead_letter_queue: c.dead_letter_queue ?? null, settings: c.settings ?? {} }]
        })),
      }
    }),
    turnstile: Object.fromEntries(widgets.map((w) => [w.name, { sitekey: w.sitekey, domains: [...(w.domains ?? [])].sort(), mode: w.mode, bot_fight_mode: w.bot_fight_mode, clearance_level: w.clearance_level, region: w.region, offlabel: w.offlabel }])),
    durableObjects: Object.fromEntries(dos.map((n) => [`${n.script}:${n.class}`, { use_sqlite: Boolean(n.use_sqlite) }])),
    aiGateways: Object.fromEntries(gateways.map((g) => [g.id, {}])),
    workflows: Object.fromEntries(workflows.map((w) => [w.name, { script_name: w.script_name ?? null, class_name: w.class_name ?? null }])),
    tunnels: Object.fromEntries(tunnels.map((t) => [t.name, {}])),
    workerDomains: Object.fromEntries(domains.map((d) => [d.hostname, { service: d.service ?? null }])),
    account: { settings: accountSettings, subdomain: short(String(subdomain?.subdomain ?? '')) },
  }
}

/** A key as one path segment: only % and / are escaped. */
export const segment = (key: string) => key.replaceAll('%', '%25').replaceAll('/', '%2F')

/** A snapshot as path -> JSON text. Arrays are leaves, and an empty object is a leaf, so a new empty resource shows. */
export function flatten(value: unknown, prefix = '', out = new Map<string, string>()): Map<string, string> {
  if (value && typeof value === 'object' && !Array.isArray(value) && Object.keys(value).length) {
    for (const [k, v] of Object.entries(value)) flatten(v, prefix ? `${prefix}/${segment(k)}` : segment(k), out)
  } else out.set(prefix, JSON.stringify(value ?? null))
  return out
}

export interface Change { path: string; before?: string; after?: string }

/** Every leaf that differs between two snapshots. */
export function changes(before: Deep, after: Deep): Change[] {
  const a = flatten(before), b = flatten(after), out: Change[] = []
  for (const path of [...new Set([...a.keys(), ...b.keys()])].sort()) {
    if (a.get(path) !== b.get(path)) out.push({ path, ...(a.has(path) && { before: a.get(path) }), ...(b.has(path) && { after: b.get(path) }) })
  }
  return out
}

/** Whether `path` is `prefix` or under it. An empty resource is a leaf at its own path, so a prefix under it matches too. */
export const under = (path: string, prefix: string) => path === prefix || path.startsWith(prefix + '/') || prefix.startsWith(path + '/')

const DEEP_EMPTY = ['workers', 'kv', 'd1', 'queues', 'turnstile', 'durableObjects', 'aiGateways', 'workflows', 'tunnels', 'workerDomains'] as const
export const isDeepEmpty = (s: Deep) => DEEP_EMPTY.every((k) => !Object.keys(s[k]).length)

/** reset(), then the other things a snapshot reads. Throws if anything is left. */
export async function resetAll(cf: Cf, log: (s: string) => void = () => {}): Promise<void> {
  await reset(cf, log)
  for (const g of await cf.list(`${A}/ai-gateway/gateways`)) await cf.ok('DELETE', `${A}/ai-gateway/gateways/${g.id}`)
  for (const w of await cf.list(`${A}/workflows`)) await cf.ok('DELETE', `${A}/workflows/${w.name}`)
  for (const t of await cf.list(`${A}/cfd_tunnel?is_deleted=false`)) await cf.ok('DELETE', `${A}/cfd_tunnel/${t.id}`)
  for (const d of await cf.list(`${A}/workers/domains`)) await cf.ok('DELETE', `${A}/workers/domains/${d.id}`)
  const after = await deepSnapshot(cf)
  if (!isDeepEmpty(after)) throw new Error(`reset left: ${JSON.stringify(Object.fromEntries(DEEP_EMPTY.map((k) => [k, Object.keys(after[k])])))}`)
}
