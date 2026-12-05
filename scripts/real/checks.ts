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
  cf: Cf; refs: Refs; reply: string; calls?: Call[]; pollKvMs: number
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
/** The last successful secret PUT on `script` for `name`, as the text sent. */
function secretSent(calls: Call[], script: string, name: string): string | undefined {
  const puts = writes(calls).filter((c) => c.method === 'PUT' && c.path.endsWith(`/workers/scripts/${script}/secrets`) && bodyOf(c)?.name === name)
  return puts.length ? bodyOf(puts.at(-1)!).text : undefined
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
}

export async function runChecks(cf: Cf, task: Task, refs: Refs, reply: string, opts: { pollKvMs?: number; calls?: Call[] } = {}): Promise<Result> {
  const f = CHECKS[task.id]
  if (!f) throw new Error(`no checks coded for ${task.id}`)
  const ctx: Ctx = { cf, refs, reply, calls: opts.calls, pollKvMs: opts.pollKvMs ?? 90_000, out: [] }
  await f(ctx)
  const pass = ctx.out.every((c) => c.pass || c.soft)
  return { task: task.id, pass, checks: ctx.out }
}
