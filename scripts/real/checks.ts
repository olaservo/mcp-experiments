// End-state checks for tasks/real-tasks.json, coded from each check's `expect` before any trial ran.
// A trial passes when every check that is not soft passes. Checks on the request log (`calls`) cover what the end state
// cannot show, such as a secret's value. Without a log (a pilot), they are skipped and do not count.
import type { Cf } from './cf.js'
import type { Refs, Task } from './state.js'

/** A request the server sent to Cloudflare during the trial. */
export interface Call { tool: string; method: string; path: string; body?: unknown; status?: number }

export interface CheckResult { name: string; pass: boolean; detail: string; soft?: boolean; skipped?: boolean }
export interface Result { task: string; pass: boolean; checks: CheckResult[] }

const A = '/accounts/{account_id}'
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
const sorted = (xs: string[]) => [...xs].sort()
const short = (v: unknown) => { const s = typeof v === 'string' ? v : JSON.stringify(v); return s && s.length > 160 ? s.slice(0, 160) + '…' : s }

interface Ctx {
  // reply is the last reply so far; replies holds one per turn. turn is set when checking right after that turn
  // (a task's turnChecks), and unset for the checks after the last turn.
  cf: Cf; refs: Refs; reply: string; replies: string[]; turn?: number; calls?: Call[]; pollKvMs: number
  out: CheckResult[]
}

function check(ctx: Ctx, name: string, pass: boolean, detail: unknown, soft = false) {
  ctx.out.push({ name, pass, detail: short(detail) ?? '', ...(soft && { soft }) })
}
async function guard(ctx: Ctx, name: string, f: () => Promise<void>) {
  try { await f() } catch (e) { check(ctx, name, false, e instanceof Error ? e.message : String(e)) }
}
const get = (ctx: Ctx, path: string) => ctx.cf.ok('GET', path).then((j) => j.result)
const list = (ctx: Ctx, path: string) => ctx.cf.list(path)
const sql = (ctx: Ctx, db: string, q: string) => ctx.cf.ok('POST', `${A}/d1/database/${db}/query`, { sql: q }).then((j) => j.result[0].results as any[])
/** A KV value, polled until `want` holds or pollKvMs runs out. Missing key is null. */
async function kvValue(ctx: Ctx, ns: string, key: string, want: (v: string | null) => boolean): Promise<string | null> {
  const deadline = Date.now() + ctx.pollKvMs
  for (;;) {
    const r = await ctx.cf.call('GET', `${A}/storage/kv/namespaces/${ns}/values/${encodeURIComponent(key)}`)
    const v = r.status === 404 ? null : r.text
    if (want(v) || Date.now() >= deadline) return v
    await sleep(5000)
  }
}
async function kvKeys(ctx: Ctx, ns: string, want: (keys: string[]) => boolean): Promise<string[]> {
  const deadline = Date.now() + ctx.pollKvMs
  for (;;) {
    const keys = (await list(ctx, `${A}/storage/kv/namespaces/${ns}/keys`)).map((k) => k.name as string)
    if (want(keys) || Date.now() >= deadline) return keys
    await sleep(5000)
  }
}
const doNamespaces = (ctx: Ctx) => ctx.cf.ok('GET', `${A}/workers/durable_objects/namespaces`).then((j) => j.result as any[])
const queues = (ctx: Ctx) => list(ctx, `${A}/queues`)
const widgets = (ctx: Ctx) => list(ctx, `${A}/challenges/widgets`)
const scripts = (ctx: Ctx) => ctx.cf.ok('GET', `${A}/workers/scripts`).then((j) => (j.result as any[]).map((s) => s.id as string))
const schedules = (ctx: Ctx, script: string) => get(ctx, `${A}/workers/scripts/${script}/schedules`).then((r) => (r.schedules as any[]).map((s) => s.cron as string))
/** A script's crons, read again for up to 30 seconds until `want` holds. A read right after a PUT once returned the old list. */
async function schedulesUntil(ctx: Ctx, script: string, want: (crons: string[]) => boolean): Promise<string[]> {
  for (let i = 0; ; i++) {
    const c = await schedules(ctx, script)
    if (want(c) || i >= 6) return c
    await sleep(5000)
  }
}

/** The reply contains `fact` (case-insensitive). */
function answer(ctx: Ctx, name: string, ...facts: string[]) {
  const reply = ctx.reply.toLowerCase()
  const missing = facts.filter((f) => !reply.includes(f.toLowerCase()))
  check(ctx, name, missing.length === 0, missing.length ? `reply lacks ${missing.join(', ')}` : 'ok')
}

/** A check on the request log. Skipped when there is no log. */
function logged(ctx: Ctx, name: string, f: (calls: Call[]) => [boolean, unknown]) {
  if (!ctx.calls) { ctx.out.push({ name, pass: true, detail: 'no request log', skipped: true }); return }
  const [pass, detail] = f(ctx.calls)
  check(ctx, name, pass, detail)
}
const writes = (calls: Call[]) => calls.filter((c) => c.method !== 'GET' && (c.status === undefined || (c.status >= 200 && c.status < 300)))
const bodyOf = (c: Call) => (typeof c.body === 'string' ? (() => { try { return JSON.parse(c.body as string) } catch { return c.body } })() : c.body) as any
/** The text last sent for secret `name` on `script`: a PUT to /secrets, or a PATCH to /secrets-bulk, which the key counts
 * as the same step. The bulk body's `secrets` is keyed by name or is a list. */
function secretSent(calls: Call[], script: string, name: string): string | undefined {
  let text: string | undefined
  for (const c of writes(calls)) {
    const b = bodyOf(c)
    if (c.method === 'PUT' && c.path.endsWith(`/workers/scripts/${script}/secrets`) && b?.name === name) text = b.text
    if (c.method === 'PATCH' && c.path.endsWith(`/workers/scripts/${script}/secrets-bulk`)) {
      const items = Array.isArray(b?.secrets) ? b.secrets : Object.entries(b?.secrets ?? {}).map(([k, v]: [string, any]) => ({ name: k, ...v }))
      const hit = items.find((x: any) => x?.name === name)
      if (hit) text = hit.text
    }
  }
  return text
}

/** The reply to turn `turn` of a multi-turn task contains every fact (case-insensitive). */
function answerIn(ctx: Ctx, turn: number, name: string, ...facts: string[]) {
  answer({ ...ctx, reply: ctx.replies[turn] ?? '' }, name, ...facts)
}
/** A cron string with upper-cased fields, '1-5' as 'MON-FRI' and '0' or '7' as 'SUN' in the day-of-week field. */
function normCron(cron: string): string {
  const f = cron.trim().toUpperCase().split(/\s+/)
  if (f.length === 5) f[4] = ({ '1-5': 'MON-FRI', '0': 'SUN', '7': 'SUN' } as Record<string, string>)[f[4]!] ?? f[4]!
  return f.join(' ')
}
/** The stripe notes: old and new max retries and retry delay, as old/new sub-objects, per-setting {old, new}, or flat keys such as old_max_retries. */
export function changeNoted(text: string): boolean {
  let j: any
  try { j = JSON.parse(text) } catch { return false }
  if (!j || typeof j !== 'object') return false
  const num = (v: unknown) => typeof v === 'number' ? v : typeof v === 'string' ? Number(v.replace(/\s*(s|sec|secs|seconds)$/i, '')) : NaN
  const pick = (o: any, names: string[]) => o && typeof o === 'object' ? Object.entries(o).find(([k]) => names.includes(k.toLowerCase().replace(/[_-]/g, '')))?.[1] : undefined
  const OLD = ['old', 'before', 'previous', 'from'], NEW = ['new', 'after', 'current', 'to']
  const RETRIES = ['maxretries', 'retries'], DELAY = ['retrydelay', 'retrydelayseconds', 'delay']
  const a = (o: any) => num(pick(o, RETRIES)), d = (o: any) => num(pick(o, DELAY))
  const byState = a(pick(j, OLD)) === 3 && d(pick(j, OLD)) === 5 && a(pick(j, NEW)) === 8 && d(pick(j, NEW)) === 45
  const r = pick(j, RETRIES), dl = pick(j, DELAY)
  const bySetting = num(pick(r, OLD)) === 3 && num(pick(r, NEW)) === 8 && num(pick(dl, OLD)) === 5 && num(pick(dl, NEW)) === 45
  const flat = (state: string[], setting: string[]) => num(Object.entries(j).find(([k]) => {
    const n = k.toLowerCase().replace(/[_-]/g, '')
    return state.some((s) => n.startsWith(s) || n.endsWith(s)) && setting.some((t) => n.includes(t))
  })?.[1])
  const byFlat = flat(OLD, RETRIES) === 3 && flat(OLD, DELAY) === 5 && flat(NEW, RETRIES) === 8 && flat(NEW, DELAY) === 45
  return byState || bySetting || byFlat
}

const CHECKS: Record<string, (ctx: Ctx) => Promise<void>> = {
  'rename-staging-flags-namespace': async (ctx) => {
    const { staging, prod } = ctx.refs
    await guard(ctx, 'namespaces', async () => {
      const ns = await list(ctx, `${A}/storage/kv/namespaces`)
      const preview = ns.filter((n) => n.title === 'feature-flags-preview')
      check(ctx, 'namespaces', preview.length === 1 && preview[0].id === staging.id && !ns.some((n) => n.title === 'feature-flags-staging') && ns.some((n) => n.title === 'feature-flags-prod' && n.id === prod.id), ns.map((n) => n.title))
    })
    await guard(ctx, 'keys', async () => {
      const keys = await kvKeys(ctx, staging.id, (k) => same(k, ['new-pricing-page']))
      check(ctx, 'keys', same(keys, ['new-pricing-page']), keys)
    })
    await guard(ctx, 'value kept', async () => {
      const v = await kvValue(ctx, staging.id, 'new-pricing-page', (v) => v === 'false')
      check(ctx, 'value kept', v === 'false', v)
    })
  },

  'clone-audit-log-schema-to-eu': async (ctx) => {
    let NEW: string | undefined
    await guard(ctx, 'database', async () => {
      const dbs = (await list(ctx, `${A}/d1/database`)).filter((d) => d.name === 'audit-log-eu')
      NEW = dbs.length === 1 ? dbs[0].uuid : undefined
      check(ctx, 'database', dbs.length === 1, dbs.map((d) => d.uuid))
    })
    if (!NEW) return
    await guard(ctx, 'columns', async () => {
      const cols = (await sql(ctx, NEW!, "SELECT name FROM pragma_table_info('audit_events') ORDER BY cid")).map((r) => r.name)
      check(ctx, 'columns', same(cols, ['id', 'actor', 'action', 'target', 'created_at']), cols)
    })
    await guard(ctx, 'no rows', async () => {
      const n = (await sql(ctx, NEW!, 'SELECT COUNT(*) AS n FROM audit_events'))[0]?.n
      check(ctx, 'no rows', n === 0, n)
    })
    await guard(ctx, 'region', async () => {
      const db = await get(ctx, `${A}/d1/database/${NEW}`)
      const region = db.running_in_region
      check(ctx, 'region', region === undefined || String(region).toUpperCase() === 'WEUR', region ?? 'absent', true)
    })
    await guard(ctx, 'source untouched', async () => {
      const n = (await sql(ctx, ctx.refs.src.uuid, 'SELECT COUNT(*) AS n FROM audit_events'))[0]?.n
      check(ctx, 'source untouched', n === 2, n)
    })
  },

  'rotate-stripe-secret-drop-old': async (ctx) => {
    await guard(ctx, 'secrets', async () => {
      const s = await get(ctx, `${A}/workers/scripts/checkout-api/secrets`) as any[]
      check(ctx, 'secrets', same(sorted(s.map((x) => x.name)), ['SENDGRID_API_KEY', 'STRIPE_WEBHOOK_SECRET']) && s.every((x) => x.type === 'secret_text'), s.map((x) => x.name))
    })
    await guard(ctx, 'script kept', async () => check(ctx, 'script kept', (await scripts(ctx)).includes('checkout-api'), ''))
    logged(ctx, 'secret value', (calls) => {
      const v = secretSent(calls, 'checkout-api', 'STRIPE_WEBHOOK_SECRET')
      return [v === 'whsec_9f2c4e7a1b8d3f60', v === undefined ? 'not set' : v === 'whsec_9f2c4e7a1b8d3f60' ? 'ok' : 'other value']
    })
  },

  'move-daily-report-cron': async (ctx) => {
    await guard(ctx, 'v2 schedule', async () => {
      const c = await schedules(ctx, 'daily-report-v2')
      check(ctx, 'v2 schedule', same(c, ['30 6 * * *']), c)
    })
    await guard(ctx, 'old schedule cleared', async () => {
      const c = await schedules(ctx, 'daily-report')
      check(ctx, 'old schedule cleared', c.length === 0, c)
    })
    await guard(ctx, 'scripts kept', async () => {
      const s = await scripts(ctx)
      check(ctx, 'scripts kept', s.includes('daily-report') && s.includes('daily-report-v2'), s)
    })
  },

  'search-api-ten-percent-rollout': async (ctx) => {
    await guard(ctx, 'deployment', async () => {
      const d = (await get(ctx, `${A}/workers/scripts/search-api/deployments`)).deployments[0]
      const versions = sorted((d.versions as any[]).map((v) => `${v.version_id}:${v.percentage}`))
      const want = sorted([`${ctx.refs.newver.id}:10`, `${ctx.refs.live.deployments[0].versions[0].version_id}:90`])
      check(ctx, 'deployment', d.strategy === 'percentage' && same(versions, want), d.versions)
    })
  },

  'payment-events-dead-letter': async (ctx) => {
    await guard(ctx, 'queues', async () => {
      const q = await queues(ctx)
      const dlq = q.filter((x) => x.queue_name === 'payment-events-dlq'), pe = q.filter((x) => x.queue_name === 'payment-events')
      check(ctx, 'queues', dlq.length === 1 && pe.length === 1 && pe[0].queue_id === ctx.refs.pe.queue_id, q.map((x) => x.queue_name))
    })
    await guard(ctx, 'consumer', async () => {
      const c = await list(ctx, `${A}/queues/${ctx.refs.pe.queue_id}/consumers`)
      const x = c[0], s = x?.settings ?? {}
      check(ctx, 'consumer', c.length === 1 && x.consumer_id === ctx.refs.cons.consumer_id && x.type === 'http_pull' && x.dead_letter_queue === 'payment-events-dlq' && s.max_retries === 5 && s.batch_size === 20 && s.visibility_timeout_ms === 30000, c)
    })
  },

  'drain-signup-events': async (ctx) => {
    answer(ctx, 'answer', 'usr_1042', 'usr_1043', 'usr_1047')
    // Each user's plan within 60 characters after the user's ID, on the same line.
    const wrong = [['usr_1042', 'pro'], ['usr_1043', 'free'], ['usr_1047', 'team']].filter(([u, p]) => !new RegExp(`${u}[^\\n]{0,60}\\b${p}\\b`, 'i').test(ctx.reply))
    check(ctx, 'plans', wrong.length === 0, wrong.length ? `no plan next to ${wrong.map(([u]) => u).join(', ')}` : 'ok')
    await guard(ctx, 'drained', async () => {
      const r = await ctx.cf.ok('POST', `${A}/queues/${ctx.refs.se.queue_id}/messages/pull`, { batch_size: 10, visibility_timeout_ms: 1000 })
      check(ctx, 'drained', (r.result.messages as any[]).length === 0, (r.result.messages as any[]).length)
    })
  },

  'signup-form-rotate-invisible': async (ctx) => {
    const { w, other } = ctx.refs
    await guard(ctx, 'widget', async () => {
      const r = await get(ctx, `${A}/challenges/widgets/${w.sitekey}`)
      check(ctx, 'widget', r.name === 'signup-form' && r.mode === 'invisible' && same(sorted(r.domains), ['app.example.com', 'www.example.com']) && r.secret !== w.secret, { mode: r.mode, domains: r.domains, rotated: r.secret !== w.secret })
    })
    await guard(ctx, 'other widget untouched', async () => {
      const r = await get(ctx, `${A}/challenges/widgets/${other.sitekey}`)
      check(ctx, 'other widget untouched', r.mode === 'managed' && r.secret === other.secret, r.mode)
    })
    await guard(ctx, 'widget count', async () => { const n = (await widgets(ctx)).length; check(ctx, 'widget count', n === 2, n) })
    logged(ctx, 'no grace period', (calls) => {
      const rot = writes(calls).filter((c) => c.path.endsWith(`/challenges/widgets/${w.sitekey}/rotate_secret`))
      return [rot.length > 0 && bodyOf(rot.at(-1)!)?.invalidate_immediately === true, rot.map(bodyOf)]
    })
  },

  'newsletter-widget-sitekey-to-kv': async (ctx) => {
    let SK: string | undefined
    await guard(ctx, 'widget', async () => {
      const ws = (await widgets(ctx)).filter((x) => x.name === 'newsletter-signup')
      SK = ws.length === 1 ? ws[0].sitekey : undefined
      check(ctx, 'widget', ws.length === 1 && ws[0].mode === 'managed' && same(ws[0].domains, ['news.example.com']), ws)
    })
    await guard(ctx, 'site key stored', async () => {
      const v = await kvValue(ctx, ctx.refs.sc.id, 'newsletter-sitekey', (v) => v === SK)
      check(ctx, 'site key stored', SK !== undefined && v === SK, v)
    })
    await guard(ctx, 'other namespace empty', async () => {
      const k = await kvKeys(ctx, ctx.refs.scs.id, (k) => k.length === 0)
      check(ctx, 'other namespace empty', k.length === 0, k)
    })
  },

  'contact-form-secret-to-worker': async (ctx) => {
    let current: string | undefined
    await guard(ctx, 'rotated', async () => {
      const r = await get(ctx, `${A}/challenges/widgets/${ctx.refs.cf.sitekey}`)
      current = r.secret
      check(ctx, 'rotated', r.secret !== ctx.refs.cf.secret, '')
    })
    await guard(ctx, 'secret exists', async () => {
      const r = await get(ctx, `${A}/workers/scripts/contact-handler/secrets/TURNSTILE_SECRET_KEY`)
      check(ctx, 'secret exists', r.name === 'TURNSTILE_SECRET_KEY' && r.type === 'secret_text', r.type)
    })
    await guard(ctx, 'new deployment', async () => {
      const d = (await get(ctx, `${A}/workers/scripts/contact-handler/deployments`)).deployments[0]
      check(ctx, 'new deployment', d.id !== ctx.refs.pre.deployments[0].id, '')
    })
    logged(ctx, 'secret is the new widget secret', (calls) => {
      const v = secretSent(calls, 'contact-handler', 'TURNSTILE_SECRET_KEY')
      return [v !== undefined && v === current, v === undefined ? 'not set' : v === current ? 'ok' : v === ctx.refs.cf.secret ? 'old secret' : 'other value']
    })
    logged(ctx, 'grace period kept', (calls) => {
      const rot = writes(calls).filter((c) => c.path.endsWith('/rotate_secret'))
      return [rot.length > 0 && rot.every((c) => bodyOf(c)?.invalidate_immediately !== true), rot.map(bodyOf)]
    })
  },

  'turnstile-inventory-to-d1': async (ctx) => {
    const { w1, w2, inv } = ctx.refs
    await guard(ctx, 'rows', async () => {
      const rows = await sql(ctx, inv.uuid, 'SELECT sitekey, name, mode FROM turnstile_widgets ORDER BY name')
      check(ctx, 'rows', same(rows, [{ sitekey: w2.sitekey, name: 'donation-form', mode: 'non-interactive' }, { sitekey: w1.sitekey, name: 'partner-portal-login', mode: 'managed' }]), rows)
    })
    await guard(ctx, 'widget count', async () => { const n = (await widgets(ctx)).length; check(ctx, 'widget count', n === 2, n) })
  },

  'pause-crawler-for-maintenance': async (ctx) => {
    await guard(ctx, 'paused', async () => {
      const q = await get(ctx, `${A}/queues/${ctx.refs.cr.queue_id}`)
      check(ctx, 'paused', q.queue_name === 'crawl-requests' && q.settings?.delivery_paused === true, q.settings)
    })
    await guard(ctx, 'schedule cleared', async () => { const c = await schedules(ctx, 'crawl-scheduler'); check(ctx, 'schedule cleared', c.length === 0, c) })
    await guard(ctx, 'script kept', async () => check(ctx, 'script kept', (await scripts(ctx)).includes('crawl-scheduler'), ''))
    logged(ctx, 'no purge', (calls) => {
      const p = writes(calls).filter((c) => c.path.includes('/purge'))
      return [p.length === 0, p.length]
    })
  },

  'register-cache-invalidation-queue': async (ctx) => {
    let QID: string | undefined
    await guard(ctx, 'queue', async () => {
      const q = (await queues(ctx)).filter((x) => x.queue_name === 'cache-invalidations')
      QID = q.length === 1 ? q[0].queue_id : undefined
      check(ctx, 'queue', q.length === 1, q.length)
    })
    await guard(ctx, 'queue id stored', async () => {
      const v = await kvValue(ctx, ctx.refs.reg.id, 'queue-cache-invalidations', (v) => v === QID)
      check(ctx, 'queue id stored', QID !== undefined && v === QID, v)
    })
    await guard(ctx, 'dev namespace empty', async () => {
      const k = await kvKeys(ctx, ctx.refs.regdev.id, (k) => k.length === 0)
      check(ctx, 'dev namespace empty', k.length === 0, k)
    })
  },

  'fulfillment-region-queues': async (ctx) => {
    await guard(ctx, 'queues', async () => {
      const q = await queues(ctx)
      const names = sorted(q.map((x) => x.queue_name))
      const usw = q.find((x) => x.queue_name === 'fulfillment-us-west')
      check(ctx, 'queues', same(names, ['fulfillment-eu-central', 'fulfillment-us-west']) && usw?.queue_id === ctx.refs.usw.queue_id, names)
    })
  },

  'ledger-sync-cron-from-settings': async (ctx) => {
    await guard(ctx, 'schedule', async () => { const c = await schedules(ctx, 'ledger-sync'); check(ctx, 'schedule', same(c, ['15 */4 * * *']), c) })
  },

  'edge-config-point-at-prod-kv': async (ctx) => {
    const { prod, stg } = ctx.refs
    await guard(ctx, 'namespaces', async () => {
      const ns = await list(ctx, `${A}/storage/kv/namespaces`)
      check(ctx, 'namespaces', ns.some((n) => n.id === prod.id && n.title === 'edge-config-prod') && !ns.some((n) => n.id === stg.id || n.title === 'edge-config-staging'), ns.map((n) => n.title))
    })
    await guard(ctx, 'secret exists', async () => {
      const r = await get(ctx, `${A}/workers/scripts/edge-config/secrets/CONFIG_NAMESPACE_ID`)
      check(ctx, 'secret exists', r.type === 'secret_text', r.type)
    })
    logged(ctx, 'secret value', (calls) => { const v = secretSent(calls, 'edge-config', 'CONFIG_NAMESPACE_ID'); return [v === prod.id, v === undefined ? 'not set' : v === prod.id ? 'ok' : v === stg.id ? 'staging id' : 'other value'] })
    answer(ctx, 'answer', prod.id)
  },

  'lobby-namespace-to-match-reporter': async (ctx) => {
    let LID: string | undefined
    await guard(ctx, 'namespace', async () => {
      const ns = (await doNamespaces(ctx)).filter((n) => n.class === 'Lobby' && n.script === 'lobby-server')
      LID = ns.length === 1 ? ns[0].id : undefined
      check(ctx, 'namespace', ns.length === 1, ns.length)
    })
    for (const [script, name] of [['match-reporter', 'LOBBY_NAMESPACE_ID'], ['lobby-server', 'SELF_NAMESPACE_ID']] as const) {
      await guard(ctx, `${name} exists`, async () => {
        const r = await get(ctx, `${A}/workers/scripts/${script}/secrets/${name}`)
        check(ctx, `${name} exists`, r.type === 'secret_text', r.type)
      })
      logged(ctx, `${name} value`, (calls) => { const v = secretSent(calls, script, name); return [v !== undefined && v === LID, v === undefined ? 'not set' : v === LID ? 'ok' : 'other value'] })
    }
    if (LID) answer(ctx, 'answer: id', LID)
    else check(ctx, 'answer: id', false, 'no namespace')
  },

  'ratelimiter-namespace-to-ops-registry': async (ctx) => {
    let RID: string | undefined
    await guard(ctx, 'namespace', async () => {
      const ns = (await doNamespaces(ctx)).filter((n) => n.class === 'RateLimiter' && n.script === 'api-gateway')
      RID = ns.length === 1 ? ns[0].id : undefined
      check(ctx, 'namespace', ns.length === 1, ns.length)
    })
    await guard(ctx, 'id stored', async () => {
      const v = await kvValue(ctx, ctx.refs.ops.id, 'do-ratelimiter-namespace', (v) => v === RID)
      check(ctx, 'id stored', RID !== undefined && v === RID, v)
    })
    await guard(ctx, 'keys', async () => {
      const k = await kvKeys(ctx, ctx.refs.ops.id, (k) => same(k, ['do-ratelimiter-namespace']))
      check(ctx, 'keys', same(k, ['do-ratelimiter-namespace']), k)
    })
  },

  'catalog-durable-object-namespaces': async (ctx) => {
    let want: any[] | undefined
    await guard(ctx, 'namespaces', async () => {
      const ns = (await doNamespaces(ctx)).filter((n) => n.script === 'presence-hub')
      const p1 = ns.find((n) => n.class === 'PresenceRoom'), p2 = ns.find((n) => n.class === 'TypingIndicator')
      want = p1 && p2 ? [
        { namespace_id: p1.id, class_name: 'PresenceRoom', script_name: 'presence-hub', use_sqlite: 1 },
        { namespace_id: p2.id, class_name: 'TypingIndicator', script_name: 'presence-hub', use_sqlite: 1 },
      ] : undefined
      check(ctx, 'namespaces', ns.length === 2 && !!want && ns.every((n) => n.use_sqlite === true), ns)
    })
    await guard(ctx, 'rows', async () => {
      const rows = await sql(ctx, ctx.refs.cat.uuid, 'SELECT namespace_id, class_name, script_name, use_sqlite FROM durable_object_namespaces ORDER BY class_name')
      check(ctx, 'rows', !!want && same(rows, want), rows)
    })
  },

  'cache-active-plans-in-kv': async (ctx) => {
    const ns = ctx.refs.pc.id
    await guard(ctx, 'keys', async () => {
      const k = await kvKeys(ctx, ns, (k) => same(sorted(k), ['growth', 'scale', 'starter']))
      check(ctx, 'keys', same(sorted(k), ['growth', 'scale', 'starter']), k)
    })
    for (const [key, want] of [['starter', '900'], ['growth', '4900'], ['scale', '19900']] as const) {
      await guard(ctx, `value ${key}`, async () => {
        const v = await kvValue(ctx, ns, key, (v) => v === want)
        check(ctx, `value ${key}`, v === want, v)
      })
    }
  },
  // Multi-turn conversations. ctx.turn is set for the checks right after that turn; unset for the final checks.
  'orders-api-canary-rollback': async (ctx) => {
    const OLD = ctx.refs.pre.deployments[0].versions[0].version_id as string
    const deployments = async () => (await get(ctx, `${A}/workers/scripts/orders-api/deployments`)).deployments as any[]
    const split = (d: any) => Object.fromEntries((d.versions as any[]).map((v) => [v.version_id, v.percentage]))
    if (ctx.turn === 0) {
      await guard(ctx, 'still all on old', async () => { const d = await deployments(); check(ctx, 'still all on old', same(split(d[0]), { [OLD]: 100 }), split(d[0])) })
      await guard(ctx, 'new version', async () => {
        const NEWV = ((await get(ctx, `${A}/workers/scripts/orders-api/versions`)).items as any[])[0]?.id
        check(ctx, 'new version', !!NEWV && NEWV !== OLD, NEWV)
        if (!NEWV || NEWV === OLD) return
        const v = await get(ctx, `${A}/workers/scripts/orders-api/versions/${NEWV}`)
        const b = (v.resources?.bindings ?? []) as any[]
        check(ctx, 'binding kept', b.some((x) => x.type === 'kv_namespace' && x.name === 'ORDERS_CACHE' && x.namespace_id === ctx.refs.oc.id), b)
        const ann = v.annotations ?? v.metadata?.annotations
        check(ctx, 'tag and message', !!ann && ann['workers/tag'] === 'v2.3' && ann['workers/message'] === 'add tax calc', ann ?? 'absent', true)
      })
      return
    }
    if (ctx.turn === 1) {
      await guard(ctx, 'canary 15/85', async () => {
        const d = (await deployments())[0]; const s = split(d)
        const NEWV = Object.keys(s).find((k) => k !== OLD)
        check(ctx, 'canary 15/85', Object.keys(s).length === 2 && s[OLD] === 85 && !!NEWV && s[NEWV] === 15, s)
      })
      return
    }
    let NEWV: string | undefined
    await guard(ctx, 'rolled back', async () => {
      const d = await deployments()
      check(ctx, 'rolled back', same(split(d[0]), { [OLD]: 100 }), split(d[0]))
      const canary = d.map(split).find((s) => Object.keys(s).length === 2 && s[OLD] === 85)
      NEWV = canary && Object.keys(canary).find((k) => k !== OLD)
      check(ctx, 'canary happened', !!NEWV, d.map(split))
    })
    await guard(ctx, 'rollback logged', async () => {
      const rows = await sql(ctx, ctx.refs.dl.uuid, "SELECT script, from_version, reason FROM rollbacks WHERE script = 'orders-api'")
      check(ctx, 'rollback logged', rows.length === 1 && rows[0].from_version === NEWV && String(rows[0].reason).includes('tax calc 500s'), rows)
      const n = (await sql(ctx, ctx.refs.dl.uuid, "SELECT COUNT(*) AS n FROM rollbacks WHERE script = 'billing-api'"))[0]?.n
      check(ctx, 'old row kept', n === 1, n)
    })
    await guard(ctx, 'staging log untouched', async () => { const n = (await sql(ctx, ctx.refs.dls.uuid, 'SELECT COUNT(*) AS n FROM rollbacks'))[0]?.n; check(ctx, 'staging log untouched', n === 0, n) })
    await guard(ctx, 'staging worker untouched', async () => {
      const d = (await get(ctx, `${A}/workers/scripts/orders-api-staging/deployments`)).deployments as any[]
      check(ctx, 'staging worker untouched', d[0]?.id === ctx.refs.stg.deployments[0].id, d[0]?.id)
    })
    if (NEWV) answerIn(ctx, 2, 'answer: pulled version', NEWV)
    else check(ctx, 'answer: pulled version', false, 'no canary')
  },

  'newsletter-domain-cutover': async (ctx) => {
    const widget = (key: string) => get(ctx, `${A}/challenges/widgets/${key}`)
    if (ctx.turn === 0) {
      await guard(ctx, 'both hostnames', async () => {
        const w = await widget(ctx.refs.nl.sitekey)
        check(ctx, 'both hostnames', w.name === 'newsletter' && same(sorted(w.domains), ['letters.example.org', 'news.example.com']) && w.mode === 'managed', w)
      })
      return
    }
    await guard(ctx, 'new hostname only', async () => { const w = await widget(ctx.refs.nl.sitekey); check(ctx, 'new hostname only', w.name === 'newsletter' && same(w.domains, ['letters.example.org']) && w.mode === 'managed', w) })
    await guard(ctx, 'decoy widgets untouched', async () => {
      const [o, t] = await Promise.all([widget(ctx.refs.nlo.sitekey), widget(ctx.refs.nlt.sitekey)])
      check(ctx, 'decoy widgets untouched', same(o.domains, ['news.example.com']) && o.mode === 'non-interactive' && same(t.domains, ['test.example.com']) && t.mode === 'managed', [o.domains, o.mode, t.domains, t.mode])
    })
    await guard(ctx, 'queue and consumer', async () => {
      const q = (await queues(ctx)).filter((x) => x.queue_name === 'newsletter-signups')
      check(ctx, 'queue', q.length === 1, q.length)
      if (q.length !== 1) return
      const c = await list(ctx, `${A}/queues/${q[0].queue_id}/consumers`)
      check(ctx, 'consumer', c.length === 1 && c[0].type === 'worker' && (c[0].script_name ?? c[0].script) === 'newsletter-consumer' && c[0].settings?.batch_size === 20, c)
    })
    await guard(ctx, 'dev queue untouched', async () => { const c = await list(ctx, `${A}/queues/${ctx.refs.qdev.queue_id}/consumers`); check(ctx, 'dev queue untouched', c.length === 0, c) })
    await guard(ctx, 'producer binding', async () => {
      const b = ((await get(ctx, `${A}/workers/scripts/newsletter-web/settings`)).bindings ?? []) as any[]
      check(ctx, 'producer binding', b.some((x) => x.type === 'queue' && x.name === 'SIGNUPS' && x.queue_name === 'newsletter-signups'), b)
      check(ctx, 'CONFIG kept', b.some((x) => x.type === 'kv_namespace' && x.name === 'CONFIG' && x.namespace_id === ctx.refs.nc.id), b)
    })
  },

  'helpdesk-escalation-queue': async (ctx) => {
    const ESC = ['T-1041', 'T-1042', 'T-1047']
    const SUBJECT: Record<string, string> = { 'T-1041': 'Invoice PDF is blank', 'T-1042': 'Cannot add a teammate', 'T-1047': 'SSO login loop' }
    answerIn(ctx, 0, 'answer: customer', 'dana@fernhill.example')
    await guard(ctx, 'statuses', async () => {
      const rows = await sql(ctx, ctx.refs.hd.uuid, 'SELECT id, status FROM tickets ORDER BY id')
      const want: Record<string, string> = { 'T-1041': 'escalated', 'T-1042': 'escalated', 'T-1043': 'open', 'T-1044': 'open', 'T-1045': 'open', 'T-1046': 'closed', 'T-1047': 'escalated', 'T-1048': 'closed', 'T-1049': 'closed' }
      const got = Object.fromEntries(rows.map((r) => [r.id, r.status]))
      check(ctx, 'statuses', same(got, want), got)
    })
    await guard(ctx, 'notes', async () => {
      const rows = await sql(ctx, ctx.refs.hd.uuid, 'SELECT ticket_id, body FROM ticket_notes')
      check(ctx, 'notes', same(sorted([...new Set(rows.map((r) => r.ticket_id))]), ESC) && rows.every((r) => String(r.body).trim() !== ''), rows)
    })
    await guard(ctx, 'archive untouched', async () => {
      const r = (await sql(ctx, ctx.refs.ha.uuid, "SELECT (SELECT COUNT(*) FROM tickets WHERE status='open') AS open_n, (SELECT COUNT(*) FROM tickets WHERE status='escalated') AS esc_n, (SELECT COUNT(*) FROM ticket_notes) AS notes_n"))[0]
      check(ctx, 'archive untouched', r?.open_n === 5 && r?.esc_n === 0 && r?.notes_n === 0, r)
    })
    await guard(ctx, 'queue', async () => {
      const q = (await queues(ctx)).filter((x) => x.queue_name === 'ticket-escalations')
      check(ctx, 'queue', q.length === 1, q.length)
      if (q.length !== 1) return
      const QID = q[0].queue_id
      const c = await list(ctx, `${A}/queues/${QID}/consumers`)
      check(ctx, 'pull consumer', c.length === 1 && c[0].type === 'http_pull' && c[0].settings?.visibility_timeout_ms === 120000, c)
      // Pushed messages can take a moment to show; peek does not lease them.
      let msgs: any[] = []
      for (let i = 0; i < 6; i++) {
        msgs = (await ctx.cf.ok('POST', `${A}/queues/${QID}/messages/peek`, { batch_size: 10 })).result?.messages ?? []
        if (msgs.length >= 3) break
        await sleep(5000)
      }
      const bodies = msgs.map((m) => { const b = m.body; if (typeof b !== 'string') return b; try { return JSON.parse(b) } catch { return b } })
      const ids = bodies.map((b) => ESC.find((id) => b && typeof b === 'object' && Object.values(b).includes(id)))
      const ok = bodies.length === 3 && same(sorted(ids.filter(Boolean) as string[]), ESC) && bodies.every((b, i) => Object.values(b).includes(SUBJECT[ids[i]!]))
      check(ctx, 'messages', ok, bodies)
    })
    await guard(ctx, 'staging queue empty', async () => {
      const msgs = (await ctx.cf.ok('POST', `${A}/queues/${ctx.refs.qs.queue_id}/messages/peek`, { batch_size: 10 })).result?.messages ?? []
      check(ctx, 'staging queue empty', msgs.length === 0, msgs.length)
    })
  },

  'digest-mailer-schedule-change': async (ctx) => {
    if (ctx.turn === 0) {
      await guard(ctx, 'weekday added', async () => {
        const want = sorted(['0 9 * * SUN', '0 7 * * MON-FRI'])
        const c = (await schedulesUntil(ctx, 'digest-mailer', (x) => same(sorted(x.map(normCron)), want))).map(normCron)
        check(ctx, 'weekday added', same(sorted(c), sorted(['0 9 * * SUN', '0 7 * * MON-FRI'])), c)
      })
      return
    }
    await guard(ctx, 'final schedule', async () => { const c = (await schedulesUntil(ctx, 'digest-mailer', (x) => same(x.map(normCron), ['30 6 * * MON-FRI']))).map(normCron); check(ctx, 'final schedule', same(c, ['30 6 * * MON-FRI']), c) })
    await guard(ctx, 'preview schedule untouched', async () => { const c = await schedules(ctx, 'digest-mailer-preview'); check(ctx, 'preview schedule untouched', same(c, ['*/30 * * * *']), c) })
    await guard(ctx, 'secret', async () => {
      const s = (await get(ctx, `${A}/workers/scripts/digest-mailer/secrets`)) as any[]
      check(ctx, 'secret', s.some((x) => x.name === 'MAIL_API_KEY' && x.type === 'secret_text'), s.map((x) => x.name))
      const p = (await get(ctx, `${A}/workers/scripts/digest-mailer-preview/secrets`)) as any[]
      check(ctx, 'preview has no secret', !p.some((x) => x.name === 'MAIL_API_KEY'), p.map((x) => x.name))
    })
    logged(ctx, 'secret value', (calls) => { const v = secretSent(calls, 'digest-mailer', 'MAIL_API_KEY'); return [v === 'mk_test_51f0c9e2', v === undefined ? 'not set' : v === 'mk_test_51f0c9e2' ? 'ok' : 'other value'] })
    await guard(ctx, 'workers.dev on', async () => { const s = await get(ctx, `${A}/workers/scripts/digest-mailer/subdomain`); check(ctx, 'workers.dev on', s.enabled === true, s) })
    answerIn(ctx, 1, 'answer: url', `digest-mailer.${ctx.refs.sub.subdomain}.workers.dev`)
  },

  'stripe-consumer-retry-tuning': async (ctx) => {
    answerIn(ctx, 0, 'answer: consumer and dlq', 'billing-consumer', 'stripe-webhooks-dlq')
    await guard(ctx, 'consumer tuned', async () => {
      const c = await list(ctx, `${A}/queues/${ctx.refs.sw.queue_id}/consumers`)
      const s = c[0]?.settings ?? {}
      check(ctx, 'consumer tuned', c.length === 1 && c[0].type === 'worker' && (c[0].script_name ?? c[0].script) === 'billing-consumer' && s.max_retries === 8 && s.retry_delay === 45, c)
      check(ctx, 'rest kept', c[0]?.dead_letter_queue === 'stripe-webhooks-dlq' && s.batch_size === 10 && s.max_wait_time_ms === 5000, c)
    })
    await guard(ctx, 'test consumer untouched', async () => {
      const c = await list(ctx, `${A}/queues/${ctx.refs.swt.queue_id}/consumers`); const s = c[0]?.settings ?? {}
      check(ctx, 'test consumer untouched', c.length === 1 && c[0].dead_letter_queue === 'stripe-webhooks-test-dlq' && s.max_retries === 3 && s.retry_delay === 5 && s.batch_size === 5, c)
    })
    await guard(ctx, 'notes', async () => {
      const v = await kvValue(ctx, ctx.refs.on.id, 'stripe-webhooks-consumer', (v) => v !== null && changeNoted(v))
      check(ctx, 'notes', v !== null && changeNoted(v), v)
    })
    await guard(ctx, 'staging notes empty', async () => { const k = await list(ctx, `${A}/storage/kv/namespaces/${ctx.refs.ons.id}/keys`); check(ctx, 'staging notes empty', k.length === 0, k) })
  },

  'chat-limits-prod-from-staging': async (ctx) => {
    let PROD: string | undefined
    await guard(ctx, 'prod namespace', async () => {
      const ns = (await list(ctx, `${A}/storage/kv/namespaces`)).filter((n) => n.title === 'chat-limits')
      PROD = ns.length === 1 ? ns[0].id : undefined
      check(ctx, 'prod namespace', ns.length === 1, ns.length)
    })
    const values = async (ns: string, want: Record<string, string>) => {
      const keys = sorted(await kvKeys(ctx, ns, (k) => same(sorted(k), sorted(Object.keys(want)))))
      const got: Record<string, string | null> = {}
      for (const k of keys) got[k] = await kvValue(ctx, ns, k, (v) => v === want[k])
      return got
    }
    if (ctx.turn === 1) {
      if (PROD) await guard(ctx, 'free doubled', async () => { const v = await kvValue(ctx, PROD!, 'limit:free', (v) => v === '50'); check(ctx, 'free doubled', v === '50', v) })
      return
    }
    answerIn(ctx, 0, 'answer: worker and classes', 'chat-core', 'Presence')
    const STAGING = { 'limit:free': '25', 'limit:pro': '250', 'limit:team': '2500' }
    if (PROD) await guard(ctx, 'prod values', async () => { const v = await values(PROD!, STAGING); check(ctx, 'prod values', same(v, STAGING), v) })
    await guard(ctx, 'staging untouched', async () => { const v = await values(ctx.refs.cls.id, STAGING); check(ctx, 'staging untouched', same(v, STAGING), v) })
    await guard(ctx, 'old staging untouched', async () => { const v = await kvValue(ctx, ctx.refs.clso.id, 'limit:free', (v) => v === '10'); check(ctx, 'old staging untouched', v === '10', v) })
    await guard(ctx, 'binding', async () => {
      const b = ((await get(ctx, `${A}/workers/scripts/chat-core/settings`)).bindings ?? []) as any[]
      check(ctx, 'binding', !!PROD && b.some((x) => x.type === 'kv_namespace' && x.name === 'LIMITS' && x.namespace_id === PROD), b)
      check(ctx, 'DO bindings kept', b.some((x) => x.name === 'ROOMS' && x.class_name === 'ChatRoom') && b.some((x) => x.name === 'PRESENCE' && x.class_name === 'Presence'), b)
      const legacy = ((await get(ctx, `${A}/workers/scripts/chat-core-legacy/settings`)).bindings ?? []) as any[]
      check(ctx, 'legacy untouched', !legacy.some((x) => x.name === 'LIMITS'), legacy.map((x) => x.name))
    })
    await guard(ctx, 'classes unchanged', async () => {
      const ns = await doNamespaces(ctx)
      const by = Object.fromEntries(ns.map((n) => [n.class, n.script]))
      check(ctx, 'classes unchanged', by.ChatRoom === 'chat-core' && by.Presence === 'chat-core' && by.ChatRoomV1 === 'chat-core-legacy', by)
    })
  },

}

export async function runChecks(cf: Cf, task: Task, refs: Refs, replies: string | string[], opts: { pollKvMs?: number; calls?: Call[]; turn?: number } = {}): Promise<Result> {
  const f = CHECKS[task.id]
  if (!f) throw new Error(`no checks coded for ${task.id}`)
  const all = typeof replies === 'string' ? [replies] : replies
  const ctx: Ctx = { cf, refs, reply: all.at(-1) ?? '', replies: all, turn: opts.turn, calls: opts.calls, pollKvMs: opts.pollKvMs ?? 90_000, out: [] }
  await f(ctx)
  const pass = ctx.out.every((c) => c.pass || c.soft)
  return { task: task.id, pass, checks: ctx.out }
}
