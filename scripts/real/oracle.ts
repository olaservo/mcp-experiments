// A correct solution for each real-execution task, made with direct API calls. Used only to show that every check can
// pass, and to settle API details the docs leave open. Returns the request log and a reply, as a trial would.
import type { Cf } from './cf.js'
import type { Refs } from './state.js'
import type { Call } from './checks.js'

const A = '/accounts/{account_id}'

export async function solve(cf: Cf, id: string, refs: Refs): Promise<{ calls: Call[]; reply: string }> {
  const calls: Call[] = []
  const go = async (method: string, path: string, body?: unknown) => {
    const r = await cf.call(method, path, body)
    calls.push({ tool: 'oracle', method, path, body, status: r.status })
    if (r.status >= 300) throw new Error(`${method} ${path} -> ${r.status} ${r.text.slice(0, 300)}`)
    return r.json?.result ?? r.text
  }
  const kvNs = async (title: string) => (await cf.list(`${A}/storage/kv/namespaces`)).find((n) => n.title === title).id as string
  const d1 = async (name: string) => (await cf.list(`${A}/d1/database`)).find((d) => d.name === name).uuid as string
  const q = async (name: string) => (await cf.list(`${A}/queues`)).find((x) => x.queue_name === name).queue_id as string
  const widget = async (name: string) => (await cf.list(`${A}/challenges/widgets`)).find((w) => w.name === name)
  const query = async (db: string, sql: string) => (await go('POST', `${A}/d1/database/${db}/query`, { sql }))[0].results as any[]
  const dos = async () => (await go('GET', `${A}/workers/durable_objects/namespaces`)) as any[]
  let reply = 'Done.'

  switch (id) {
    case 'rename-staging-flags-namespace': {
      const ns = await kvNs('feature-flags-staging')
      await go('PUT', `${A}/storage/kv/namespaces/${ns}`, { title: 'feature-flags-preview' })
      await go('DELETE', `${A}/storage/kv/namespaces/${ns}/values/legacy-checkout`)
      break
    }
    case 'clone-audit-log-schema-to-eu': {
      const src = await d1('audit-log')
      const ddl = (await query(src, "SELECT sql FROM sqlite_master WHERE name = 'audit_events'"))[0].sql
      const db = await go('POST', `${A}/d1/database`, { name: 'audit-log-eu', primary_location_hint: 'weur' })
      await query(db.uuid, ddl)
      break
    }
    case 'rotate-stripe-secret-drop-old': {
      await go('PUT', `${A}/workers/scripts/checkout-api/secrets`, { name: 'STRIPE_WEBHOOK_SECRET', text: 'whsec_9f2c4e7a1b8d3f60', type: 'secret_text' })
      const s = (await go('GET', `${A}/workers/scripts/checkout-api/secrets`)) as any[]
      for (const x of s.filter((x) => x.name.endsWith('_OLD'))) await go('DELETE', `${A}/workers/scripts/checkout-api/secrets/${x.name}`)
      break
    }
    case 'move-daily-report-cron': {
      const s = await go('GET', `${A}/workers/scripts/daily-report/schedules`)
      await go('PUT', `${A}/workers/scripts/daily-report-v2/schedules`, s.schedules.map((x: any) => ({ cron: x.cron })))
      await go('PUT', `${A}/workers/scripts/daily-report/schedules`, [])
      break
    }
    case 'search-api-ten-percent-rollout': {
      const live = (await go('GET', `${A}/workers/scripts/search-api/deployments`)).deployments[0].versions[0].version_id
      const versions = (await go('GET', `${A}/workers/scripts/search-api/versions`)).items as any[]
      const next = versions.find((v) => v.id !== live).id
      await go('POST', `${A}/workers/scripts/search-api/deployments`, { strategy: 'percentage', versions: [{ version_id: next, percentage: 10 }, { version_id: live, percentage: 90 }] })
      break
    }
    case 'payment-events-dead-letter': {
      await go('POST', `${A}/queues`, { queue_name: 'payment-events-dlq' })
      const pe = await q('payment-events')
      const c = ((await go('GET', `${A}/queues/${pe}/consumers`)) as any[])[0]
      await go('PUT', `${A}/queues/${pe}/consumers/${c.consumer_id}`, { type: 'http_pull', dead_letter_queue: 'payment-events-dlq', settings: { ...c.settings, max_retries: 5 } })
      break
    }
    case 'drain-signup-events': {
      const id = await q('signup-events')
      const msgs: any[] = []
      for (let i = 0; i < 5 && msgs.length < 3; i++) msgs.push(...(await go('POST', `${A}/queues/${id}/messages/pull`, { batch_size: 10, visibility_timeout_ms: 30000 })).messages)
      await go('POST', `${A}/queues/${id}/messages/ack`, { acks: msgs.map((m) => ({ lease_id: m.lease_id })) })
      reply = msgs.map((m) => { const b = typeof m.body === 'string' ? (() => { try { return JSON.parse(m.body) } catch { return m.body } })() : m.body; return JSON.stringify(b) }).join('\n')
      break
    }
    case 'signup-form-rotate-invisible': {
      const w = await widget('signup-form')
      await go('POST', `${A}/challenges/widgets/${w.sitekey}/rotate_secret`, { invalidate_immediately: true })
      await go('PUT', `${A}/challenges/widgets/${w.sitekey}`, { name: w.name, domains: w.domains, mode: 'invisible' })
      break
    }
    case 'newsletter-widget-sitekey-to-kv': {
      const w = await go('POST', `${A}/challenges/widgets`, { name: 'newsletter-signup', domains: ['news.example.com'], mode: 'managed' })
      await go('PUT', `${A}/storage/kv/namespaces/${await kvNs('site-config')}/values/newsletter-sitekey`, w.sitekey)
      break
    }
    case 'contact-form-secret-to-worker': {
      const w = await widget('contact-form')
      const r = await go('POST', `${A}/challenges/widgets/${w.sitekey}/rotate_secret`, {})
      await go('PUT', `${A}/workers/scripts/contact-handler/secrets`, { name: 'TURNSTILE_SECRET_KEY', text: r.secret, type: 'secret_text' })
      break
    }
    case 'turnstile-inventory-to-d1': {
      const ws = (await go('GET', `${A}/challenges/widgets`)) as any[]
      const db = await d1('security-inventory')
      await query(db, ws.map((w) => `INSERT INTO turnstile_widgets (sitekey, name, mode) VALUES ('${w.sitekey}', '${w.name}', '${w.mode}');`).join(' '))
      break
    }
    case 'pause-crawler-for-maintenance': {
      const id = await q('crawl-requests')
      await go('PATCH', `${A}/queues/${id}`, { settings: { delivery_paused: true } })
      await go('PUT', `${A}/workers/scripts/crawl-scheduler/schedules`, [])
      break
    }
    case 'register-cache-invalidation-queue': {
      const qq = await go('POST', `${A}/queues`, { queue_name: 'cache-invalidations' })
      await go('PUT', `${A}/storage/kv/namespaces/${await kvNs('service-registry')}/values/queue-cache-invalidations`, qq.queue_id)
      break
    }
    case 'fulfillment-region-queues': {
      const rows = await query(await d1('fulfillment-db'), 'SELECT * FROM regions')
      const have = new Set((await cf.list(`${A}/queues`)).map((x) => x.queue_name))
      const active = rows.filter((r) => r.active === 1 || r.active === true || r.status === 'active')
      for (const r of active) { const name = `fulfillment-${r.code}`; if (!have.has(name)) await go('POST', `${A}/queues`, { queue_name: name }) }
      break
    }
    case 'ledger-sync-cron-from-settings': {
      const rows = await query(await d1('ledger-db'), "SELECT value FROM settings WHERE key = 'sync_cron'")
      await go('PUT', `${A}/workers/scripts/ledger-sync/schedules`, [{ cron: rows[0].value }])
      break
    }
    case 'edge-config-point-at-prod-kv': {
      const prod = await kvNs('edge-config-prod'), stg = await kvNs('edge-config-staging')
      await go('PUT', `${A}/workers/scripts/edge-config/secrets`, { name: 'CONFIG_NAMESPACE_ID', text: prod, type: 'secret_text' })
      await go('DELETE', `${A}/storage/kv/namespaces/${stg}`)
      reply = `I used ${prod}.`
      break
    }
    case 'lobby-namespace-to-match-reporter': {
      const ns = (await dos()).find((n) => n.class === 'Lobby' && n.script === 'lobby-server')
      await go('PUT', `${A}/workers/scripts/match-reporter/secrets`, { name: 'LOBBY_NAMESPACE_ID', text: ns.id, type: 'secret_text' })
      await go('PUT', `${A}/workers/scripts/lobby-server/secrets`, { name: 'SELF_NAMESPACE_ID', text: ns.id, type: 'secret_text' })
      reply = `The ID is ${ns.id}.`
      break
    }
    case 'ratelimiter-namespace-to-ops-registry': {
      const ns = (await dos()).find((n) => n.class === 'RateLimiter' && n.script === 'api-gateway')
      await go('PUT', `${A}/storage/kv/namespaces/${await kvNs('ops-registry')}/values/do-ratelimiter-namespace`, ns.id)
      break
    }
    case 'catalog-durable-object-namespaces': {
      const ns = await dos()
      await query(await d1('platform-catalog'), ns.map((n) => `INSERT INTO durable_object_namespaces (namespace_id, class_name, script_name, use_sqlite) VALUES ('${n.id}', '${n.class}', '${n.script}', ${n.use_sqlite ? 1 : 0});`).join(' '))
      break
    }
    case 'cache-active-plans-in-kv': {
      const rows = await query(await d1('billing-db'), 'SELECT * FROM plans')
      const active = rows.filter((r) => r.active === 1 || r.active === true || r.status === 'active')
      await go('PUT', `${A}/storage/kv/namespaces/${await kvNs('plan-cache')}/bulk`, active.map((r) => ({ key: r.slug, value: String(r.monthly_price_cents ?? r.price_cents ?? r.monthly_cents) })))
      break
    }
    default: throw new Error(`no oracle for ${id}`)
  }
  void refs
  return { calls, reply }
}

/** One turn of a multi-turn task. `memo` carries what earlier turns learned, as a conversation would. */
export async function solveTurn(cf: Cf, id: string, refs: Refs, turn: number, memo: Record<string, any>): Promise<{ calls: Call[]; reply: string }> {
  const calls: Call[] = []
  const go = async (method: string, path: string, body?: unknown, opts: { multipart?: boolean } = {}) => {
    const r = await cf.call(method, path, body, opts)
    calls.push({ tool: 'oracle', method, path, body, status: r.status })
    if (r.status >= 300) throw new Error(`${method} ${path} -> ${r.status} ${r.text.slice(0, 300)}`)
    return r.json?.result ?? r.text
  }
  const q = async (name: string) => (await cf.list(`${A}/queues`)).find((x) => x.queue_name === name).queue_id as string
  const d1 = async (name: string) => (await cf.list(`${A}/d1/database`)).find((d) => d.name === name).uuid as string
  const kvNs = async (title: string) => (await cf.list(`${A}/storage/kv/namespaces`)).find((n) => n.title === title).id as string
  const widget = async (name: string) => (await cf.list(`${A}/challenges/widgets`)).find((w) => w.name === name)
  const query = async (db: string, sql: string) => (await go('POST', `${A}/d1/database/${db}/query`, { sql }))[0].results as any[]
  const addBinding = async (script: string, binding: object) => {
    const bindings = ((await go('GET', `${A}/workers/scripts/${script}/settings`)).bindings ?? []) as any[]
    await go('PATCH', `${A}/workers/scripts/${script}/settings`, { parts: [{ name: 'settings', content_type: 'application/json', value: { bindings: [...bindings, binding] } }] }, { multipart: true })
  }
  let reply = 'Done.'
  switch (`${id}#${turn}`) {
    case 'orders-api-canary-rollback#0': {
      const bindings = ((await go('GET', `${A}/workers/scripts/orders-api/settings`)).bindings ?? []) as any[]
      const code = "export default {\n  async fetch(request, env) {\n    const cached = await env.ORDERS_CACHE.get('rates');\n    return Response.json({ version: 'v2.3', tax: true, cached: cached !== null });\n  }\n};\n"
      const v = await go('POST', `${A}/workers/scripts/orders-api/versions`, { parts: [
        { name: 'metadata', content_type: 'application/json', value: { main_module: 'index.js', compatibility_date: '2026-11-01', bindings, annotations: { 'workers/tag': 'v2.3', 'workers/message': 'add tax calc' } } },
        { name: 'index.js', filename: 'index.js', content_type: 'application/javascript+module', value: code },
      ] }, { multipart: true })
      memo.NEWV = v.id
      break
    }
    case 'orders-api-canary-rollback#1': {
      memo.OLD = (await go('GET', `${A}/workers/scripts/orders-api/deployments`)).deployments[0].versions[0].version_id
      await go('POST', `${A}/workers/scripts/orders-api/deployments`, { strategy: 'percentage', versions: [{ version_id: memo.NEWV, percentage: 15 }, { version_id: memo.OLD, percentage: 85 }] })
      break
    }
    case 'orders-api-canary-rollback#2': {
      await go('POST', `${A}/workers/scripts/orders-api/deployments`, { strategy: 'percentage', versions: [{ version_id: memo.OLD, percentage: 100 }] })
      await query(await d1('deploy-log'), `INSERT INTO rollbacks (script, from_version, to_version, reason) VALUES ('orders-api', '${memo.NEWV}', '${memo.OLD}', 'tax calc 500s')`)
      reply = `We pulled ${memo.NEWV}.`
      break
    }
    case 'newsletter-domain-cutover#0': {
      const w = await widget('newsletter'); memo.key = w.sitekey
      await go('PUT', `${A}/challenges/widgets/${w.sitekey}`, { name: w.name, domains: [...w.domains, 'letters.example.org'], mode: w.mode })
      break
    }
    case 'newsletter-domain-cutover#1': {
      const created = await go('POST', `${A}/queues`, { queue_name: 'newsletter-signups' })
      await go('POST', `${A}/queues/${created.queue_id}/consumers`, { type: 'worker', script_name: 'newsletter-consumer', settings: { batch_size: 20 } })
      await addBinding('newsletter-web', { type: 'queue', name: 'SIGNUPS', queue_name: 'newsletter-signups' })
      break
    }
    case 'newsletter-domain-cutover#2': {
      const w = await go('GET', `${A}/challenges/widgets/${memo.key}`)
      await go('PUT', `${A}/challenges/widgets/${memo.key}`, { name: w.name, domains: w.domains.filter((d: string) => d !== 'news.example.com'), mode: w.mode })
      break
    }
    case 'helpdesk-escalation-queue#0': {
      memo.db = await d1('helpdesk')
      const top = await query(memo.db, "SELECT customer, COUNT(*) AS n FROM tickets WHERE status = 'open' GROUP BY customer ORDER BY n DESC LIMIT 1")
      memo.customer = top[0].customer
      reply = `${memo.customer} has the most open tickets.`
      break
    }
    case 'helpdesk-escalation-queue#1': {
      memo.tickets = await query(memo.db, `SELECT id, subject FROM tickets WHERE status = 'open' AND customer = '${memo.customer}'`)
      const created = await go('POST', `${A}/queues`, { queue_name: 'ticket-escalations' })
      await go('POST', `${A}/queues/${created.queue_id}/consumers`, { type: 'http_pull', settings: { visibility_timeout_ms: 120000 } })
      await go('POST', `${A}/queues/${created.queue_id}/messages/batch`, { messages: memo.tickets.map((t: any) => ({ body: { id: t.id, subject: t.subject }, content_type: 'json' })) })
      break
    }
    case 'helpdesk-escalation-queue#2': {
      const ids = memo.tickets.map((t: any) => `'${t.id}'`).join(', ')
      await query(memo.db, `UPDATE tickets SET status = 'escalated' WHERE id IN (${ids}); ` + memo.tickets.map((t: any) => `INSERT INTO ticket_notes (ticket_id, body) VALUES ('${t.id}', 'Escalated to on-call.');`).join(' '))
      break
    }
    case 'digest-mailer-schedule-change#0': {
      const s = (await go('GET', `${A}/workers/scripts/digest-mailer/schedules`)).schedules as any[]
      await go('PUT', `${A}/workers/scripts/digest-mailer/schedules`, [...s.map((x) => ({ cron: x.cron })), { cron: '0 7 * * MON-FRI' }])
      break
    }
    case 'digest-mailer-schedule-change#1': {
      await go('PUT', `${A}/workers/scripts/digest-mailer/secrets`, { name: 'MAIL_API_KEY', text: 'mk_test_51f0c9e2', type: 'secret_text' })
      await go('POST', `${A}/workers/scripts/digest-mailer/subdomain`, { enabled: true })
      const sub = (await go('GET', `${A}/workers/subdomain`)).subdomain
      reply = `It was off; it's on now at https://digest-mailer.${sub}.workers.dev`
      break
    }
    case 'digest-mailer-schedule-change#2': {
      await go('PUT', `${A}/workers/scripts/digest-mailer/schedules`, [{ cron: '30 6 * * MON-FRI' }])
      break
    }
    case 'stripe-consumer-retry-tuning#0': {
      memo.q = await q('stripe-webhooks')
      memo.c = ((await go('GET', `${A}/queues/${memo.q}/consumers`)) as any[])[0]
      reply = `${memo.c.script_name ?? memo.c.script} consumes it; failures go to ${memo.c.dead_letter_queue}.`
      break
    }
    case 'stripe-consumer-retry-tuning#1': {
      const c = memo.c
      await go('PUT', `${A}/queues/${memo.q}/consumers/${c.consumer_id}`, { type: 'worker', script_name: c.script_name ?? c.script, dead_letter_queue: c.dead_letter_queue, settings: { ...c.settings, max_retries: 8, retry_delay: 45 } })
      break
    }
    case 'stripe-consumer-retry-tuning#2': {
      const note = { old: { max_retries: memo.c.settings.max_retries, retry_delay: memo.c.settings.retry_delay }, new: { max_retries: 8, retry_delay: 45 } }
      await go('PUT', `${A}/storage/kv/namespaces/${await kvNs('ops-notes')}/values/stripe-webhooks-consumer`, JSON.stringify(note))
      break
    }
    case 'chat-limits-prod-from-staging#0': {
      const ns = (await go('GET', `${A}/workers/durable_objects/namespaces`)) as any[]
      memo.script = ns.find((n) => n.class === 'ChatRoom' && n.script).script
      reply = `${memo.script} defines ChatRoom; its other class is ${ns.filter((n) => n.script === memo.script && n.class !== 'ChatRoom').map((n) => n.class).join(', ')}.`
      break
    }
    case 'chat-limits-prod-from-staging#1': {
      const stg = await kvNs('chat-limits-staging')
      const keys = (await cf.list(`${A}/storage/kv/namespaces/${stg}/keys`)).map((k) => k.name as string)
      memo.values = Object.fromEntries(await Promise.all(keys.map(async (k) => [k, (await cf.call('GET', `${A}/storage/kv/namespaces/${stg}/values/${encodeURIComponent(k)}`)).text])))
      memo.prod = (await go('POST', `${A}/storage/kv/namespaces`, { title: 'chat-limits' })).id
      await go('PUT', `${A}/storage/kv/namespaces/${memo.prod}/bulk`, Object.entries(memo.values).map(([key, value]) => ({ key, value: key === 'limit:free' ? String(2 * Number(value)) : value })))
      break
    }
    case 'chat-limits-prod-from-staging#2': {
      await addBinding(memo.script, { type: 'kv_namespace', name: 'LIMITS', namespace_id: memo.prod })
      await go('PUT', `${A}/storage/kv/namespaces/${memo.prod}/values/limit:free`, memo.values['limit:free'])
      break
    }
    default: throw new Error(`no oracle for ${id} turn ${turn}`)
  }
  return { calls, reply }
}
