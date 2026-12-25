// A stand-in for the account behind the catalog's tools. It keeps the state one job starts from as documents by API path,
// and answers every tool of the catalog from its method and path template:
//   GET     a document, or the documents one level below a collection, filtered by the query. An empty collection is [].
//   POST    to a collection creates a document under a new ID. An action it has no rule for is refused, and marked in the log.
//   PUT     replaces a document, PATCH merges into it, DELETE removes it and what is below it.
// It refuses what an API refuses: arguments that do not fit the tool's schema, a path that names something that does not
// exist, and an ID in a body that is nowhere in the account. `special` has the rules for DNS batches, KV values, a Worker's
// bindings and versions, API operations and cache purges. A job can add `effects`, for calls whose result is not one of these.
import { createHash } from 'node:crypto'
import { DatabaseSync } from 'node:sqlite'
import { Ajv2020 } from 'ajv/dist/2020.js'
import { checkArguments, type Tool } from '../../src/vendor/forge/_/tool.js'

export const ACCOUNT = '4f1c2a9e7b3d4c5e8a6f0b1d2c3e4f5a'
export const NOW = '2026-12-25T14:00:00Z'
type Json = Record<string, any>
/** What a call does besides the rules above. `where` is a part its query and body must have, and `whileExists` a document that must be there. */
export interface Effect {
  on: string; where?: Json; whileExists?: string; error?: string
  /** The times, in ms, that the body's `timeframe` must overlap. */
  during?: [number, number]
  /** Counts for these times, in ms. Another `timeframe` gets counts in proportion, over the week that is kept. */
  counted?: [number, number]
  returns?: unknown; sets?: Record<string, unknown>; removes?: string[]
  /** Fields a created document gets: in the reply as well, or only when it is read afterwards. */
  adds?: Json; later?: Json
  /** Fields changed in other documents, before the call does what it does. */
  merges?: Record<string, Json>
  /** Keeps the items of a list in the result whose name starts with one of the call's values, and refuses a value that fits none. */
  pick?: { by: string; list: string; name: string }
}
/** `{account_id}` in a path stands for the account. */
export interface World {
  docs: Record<string, unknown>
  /** A second path to a document, or to all below it: from its key to its value. */
  alias?: Record<string, string>
  effects?: Effect[]
  /** Paths where a query or body field picks the document: `/tags` with `resource_id` is `/tags/<resource_id>`. */
  keyed?: Record<string, string>
  /** Lists made from other documents: those whose path fits `of` and that have `where`. */
  views?: Record<string, { of: string; where?: Json }>
  /** Actions that create a document in a collection. */
  creates?: Record<string, string>
  /** Collections that are a list inside a document. */
  within?: Record<string, { doc: string; field: string }>
  /** Lists returned in a field of an object. */
  wrap?: Record<string, string>
  /** Lists of the values a field has in the documents that fit `of`. */
  distinct?: Record<string, { of: string; field: string }>
  /** Databases by path: the script that makes each one, and the one a restore to `at` brings back. */
  sqlite?: Record<string, { now: string; restored?: string; at?: string; bookmark?: string }>
}
export interface Logged { tool: string; method: string; path: string; query?: unknown; body?: unknown; status: number; error?: string; unsupported?: boolean; result?: unknown }

const PARAM = /^\{(.+)\}$/
const segments = (path: string) => path.split('/').filter(Boolean)
const isId = (text: string) => /^[0-9a-f]{32}$|^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(text)
const isObject = (value: unknown): value is Json => typeof value === 'object' && value !== null && !Array.isArray(value)

class Refused extends Error { constructor(readonly status: number, message: string, readonly unsupported = false) { super(message) } }
const NOT_SPECIAL = Symbol()

export class StandIn {
  readonly docs = new Map<string, any>()
  private readonly alias: [string, string][]
  private readonly effects: Effect[]
  private readonly world: World
  readonly log: Logged[] = []
  private readonly ajv = new Ajv2020({ strict: false, validateFormats: false, allErrors: true, logger: false })
  private readonly templates: string[][]
  /** Templates by method, to tell a collection from an action. */
  private readonly methods = new Set<string>()
  private created = 0
  private readonly databases = new Map<string, DatabaseSync>()

  constructor(private readonly tools: ReadonlyMap<string, Tool>, world: World, private readonly question = '') {
    const here = (text: string) => text.replaceAll('{account_id}', ACCOUNT)
    const world_ = JSON.parse(here(JSON.stringify(world))) as World
    for (const [path, doc] of Object.entries(world_.docs)) this.docs.set(path, doc)
    this.alias = Object.entries(world_.alias ?? {})
    this.effects = world_.effects ?? []
    this.world = world_
    this.templates = [...new Set([...tools.values()].map((tool) => tool.path))].map(segments)
    for (const tool of tools.values()) this.methods.add(`${tool.method} ${tool.path.replace(/\{[^}]+\}/g, '{}')}`)
  }

  call(name: string, args: Json): { status: number; body: Json } {
    const tool = this.tools.get(name)
    const entry: Logged = { tool: name, method: tool?.method ?? '', path: tool?.path ?? '', query: args.query, body: args.body, status: 200 }
    this.log.push(entry)
    try {
      if (!tool) throw new Refused(404, `Tool ${name} not found`)
      this.checkSchema(tool, args)
      entry.path = this.keyed(this.concrete(tool, args), args)
      // A dry run is checked as the call would be, keeps nothing and has no result.
      const before = args.query?.dry_run === true ? structuredClone([...this.docs]) : undefined
      let result = hideSecrets(structuredClone(this.answer(tool, entry.path, args) ?? null), tool.method === 'GET')
      if (before) {
        result = null
        this.docs.clear()
        for (const [path, doc] of before) this.docs.set(path, doc)
      }
      entry.result = result
      const info = Array.isArray(result) ? { result_info: { page: 1, per_page: 50, count: result.length, total_count: result.length } } : {}
      return { status: 200, body: { success: true, errors: [], messages: [], result, ...info } }
    } catch (error) {
      entry.status = error instanceof Refused ? error.status : 400
      entry.error = error instanceof Error ? error.message : String(error)
      if (error instanceof Refused && error.unsupported) entry.unsupported = true
      return { status: entry.status, body: { success: false, errors: [{ code: entry.status * 10, message: entry.error }], messages: [], result: null } }
    }
  }

  state(): { docs: Record<string, unknown>; log: Logged[] } {
    // SQL that wrote something shows as a document.
    for (const [path, db] of this.databases) if ((db.prepare('SELECT total_changes() AS n').get() as { n: number }).n > this.seeded.get(db)!) this.docs.set(`${path}/written`, true)
    return { docs: Object.fromEntries(this.docs), log: this.log }
  }

  private checkSchema(tool: Tool, args: Json): void {
    checkArguments(tool, args)
    // Several schemas have a oneOf whose branches overlap, so that valid arguments fit two. The API takes them.
    const validate = this.ajv.compile(JSON.parse(JSON.stringify(tool.inputSchema).replaceAll('"oneOf":', '"anyOf":')))
    // The API takes a ruleset without its ID, which is in the path, though the schema asks for it.
    if (validate(/^rulesets_(entrypoint_)?update$/.test(tool.name) && isObject(args.body) ? { ...args, body: { id: 'in the path', ...args.body } } : args)) return
    const problems = [...new Set((validate.errors ?? []).filter((e) => !['anyOf', 'oneOf', 'if'].includes(e.keyword)).map((e) => `${e.instancePath.slice(1).replaceAll('/', '.') || 'arguments'} ${e.message}${e.params?.allowedValues ? `: ${e.params.allowedValues.join(', ')}` : ''}${e.params?.additionalProperty ? `: ${e.params.additionalProperty}` : ''}`))]
    throw new Refused(400, `Invalid request: ${problems.slice(0, 6).join('; ') || 'the arguments do not fit the schema'}`)
  }

  /** The path with its parameters filled in, once everything it names is known to exist. */
  private concrete(tool: Tool, args: Json): string {
    const given = { ...args.path } as Json
    const template = segments(tool.path)
    const words = (tool.inputSchema.properties?.path as Json | undefined)?.properties ?? {}
    // Some tools take a database's name for its ID.
    if (/database name/i.test(JSON.stringify(words.database_id ?? ''))) given.database_id = this.children(`/accounts/${ACCOUNT}/d1/database`).find((one) => one.name === given.database_id)?.uuid ?? given.database_id
    const whole = this.canonical(`/${template.map((segment) => { const param = PARAM.exec(segment)?.[1]; return param ? given[param] : segment }).join('/')}`)
    if (this.effectFor(tool.method, whole, args, true)) return whole
    let path = ''
    template.forEach((segment, at) => {
      const param = PARAM.exec(segment)?.[1]
      if (!param) return void (path += `/${segment}`)
      const value = String(given[param])
      path += `/${value}`
      if (param === 'account_id' && value !== ACCOUNT) throw new Refused(403, `No access to account ${value}`)
      if (value === ACCOUNT || words[param]?.enum || this.exists(this.canonical(path)) || this.world.distinct?.[path] || this.inList(this.canonical(path))) return
      const last = at === template.length - 1
      if (last && tool.method === 'PUT' && !this.creates(template.slice(0, -1))) return
      throw new Refused(404, `${param} ${value} not found`)
    })
    return this.canonical(path)
  }

  private canonical(path: string): string {
    for (const [from, to] of this.alias) if (path === from || path.startsWith(`${from}/`)) return to + path.slice(from.length)
    // A Worker goes by its ID or its name, its versions are the same under both APIs, and `latest` is the newest.
    const worker = /^(.*\/workers\/)(workers\/([^/]+)|scripts\/([^/]+)(?=\/versions))(\/.*)?$/.exec(path)
    if (!worker) return path
    const known = this.workerNamed(worker[3] ?? worker[4]!)
    if (!known) return path
    const versions = `${known.path}/versions`
    return `${known.path}${(worker[5] ?? '').replace(/^\/versions\/latest(?=\/|$)/, () => `/versions/${this.newest(versions).id}`)}`
  }

  private workerNamed(name: string): { path: string; name: string } | undefined {
    for (const [path, doc] of this.docs) if (/\/workers\/workers\/[^/]+$/.test(path) && (doc.id === name || doc.name === name)) return { path, name: doc.name }
    return undefined
  }

  private newest(versions: string): Json {
    return this.children(versions).reduce((a, b) => (b.number > a.number ? b : a))
  }

  private exists(path: string): boolean {
    if (this.docs.has(path)) return true
    for (const known of this.docs.keys()) if (known.startsWith(`${path}/`)) return true
    return false
  }

  /** An item of a list inside a document, such as a rule of a ruleset. */
  private inList(path: string): { holder: Json; field: string; id: string } | undefined {
    const id = path.split('/').at(-1)!
    const within = this.world.within?.[path.slice(0, -id.length - 1)]
    const holder = within && this.docs.get(within.doc)
    return holder?.[within!.field]?.some((one: Json) => one.id === id) ? { holder, field: within!.field, id } : undefined
  }

  private creates(template: string[]): boolean {
    return this.methods.has(`POST /${template.map((s) => (PARAM.test(s) ? '{}' : s)).join('/')}`)
  }

  /** The parameter that names an item of this collection, or undefined when the path is not a collection. */
  private itemParam(template: string[]): string | undefined {
    return PARAM.exec(this.templates.find((t) => t.length === template.length + 1 && PARAM.test(t.at(-1)!) && template.every((s, i) => s === t[i] || (PARAM.test(s) && PARAM.test(t[i]!))))?.at(-1) ?? '')?.[1]
  }

  private isFixed(path: string): boolean {
    const parts = segments(path)
    return this.templates.some((t) => t.length === parts.length && !PARAM.test(t.at(-1)!) && t.every((s, i) => PARAM.test(s) || s === parts[i]))
  }

  private children(path: string): any[] {
    const below = (known: string) => known.startsWith(`${path}/`) && !known.slice(path.length + 1).includes('/') && !this.isFixed(known)
    const own = [...this.docs].filter(([known]) => below(known)).map(([, doc]) => doc)
    const others = this.alias.filter(([from]) => below(from)).map(([from, to]) => ({ ...this.docs.get(to), id: from.split('/').at(-1) }))
    return [...own, ...others]
  }

  private effectFor(method: string, path: string, args: Json, any = false): Effect | undefined {
    const { from, to } = args.body?.timeframe ?? {}
    return this.effects.find(({ on, where, whileExists, during }) => {
      const [m, pattern] = on.split(' ') as [string, string]
      return m === method && matches(pattern, path) && (any || ((!where || includes({ ...args.query, ...args.body }, where)) && (!whileExists || this.docs.has(whileExists)) && (!during || from === undefined || (from < during[1] && to > during[0]))))
    })
  }

  private keyed(path: string, args: Json): string {
    const field = this.world.keyed?.[path]
    if (!field) return path
    const value = args.query?.[field] ?? args.body?.[field]
    if (!this.docs.has(`${path}/${value}`)) throw new Refused(404, `${field} ${value} not found`)
    return `${path}/${value}`
  }

  private readonly seeded = new Map<DatabaseSync, number>()

  /** Runs the call's SQL on the job's database, which keeps what a statement writes. */
  private sql(path: string, args: Json): unknown {
    let db = this.databases.get(path)
    if (!db) {
      db = new DatabaseSync(':memory:')
      db.exec(this.world.sqlite![path]!.now)
      this.databases.set(path, db)
      this.seeded.set(db, (db.prepare('SELECT total_changes() AS n').get() as { n: number }).n)
    }
    const run = ({ sql, params = [] }: { sql: string; params?: string[] }) => ({ success: true, results: db.prepare(sql).all(...params), meta: { changes: 0 } })
    try { return (args.body.batch ?? [args.body]).map(run) } catch (error) { throw new Refused(400, `D1_ERROR: ${(error as Error).message}`) }
  }

  /** A Worker's new bindings. `inherit` keeps the one of that name. Every change makes a version, and a deployed one is what the script runs. */
  private bind(worker: { path: string; name: string }, sent: Json[] | undefined, from: Json[], deploy: boolean, more: Json = {}): Json {
    const bindings = (sent ?? from).map((one) => {
      if (one.type !== 'inherit') return one
      const old = from.find((each) => each.name === (one.old_name ?? one.name))
      if (!old) throw new Refused(400, `No binding named ${one.old_name ?? one.name} to inherit`)
      return { ...old, name: one.name }
    })
    const id = this.freshId(`${worker.path}/versions`, true)
    const version = { ...more, id, number: this.newest(`${worker.path}/versions`).number + 1, created_on: NOW, bindings }
    this.put(`${worker.path}/versions/${id}`, version)
    if (deploy) this.deploy(worker.name, bindings)
    return version
  }

  private deploy(name: string, bindings: Json[]): void {
    const script = [...this.docs.keys()].find((path) => path.endsWith(`/workers/scripts/${name}`))!
    this.put(`${script}/settings`, { ...this.docs.get(`${script}/settings`), bindings })
    this.remove(`${script}/secrets`)
    for (const one of bindings) if (one.type === 'secret_text') this.put(`${script}/secrets/${one.name}`, one)
  }

  /** The calls whose result the general rules get wrong. */
  private special(method: string, path: string, args: Json): unknown {
    const { body, query } = args
    let m: RegExpExecArray | null
    if ((m = /^(\/zones\/[^/]+)\/(purge_cache|invalidate_cache)$/.exec(path))) return { id: m[1]!.split('/').at(-1) }
    if ((m = /^(\/zones\/[^/]+\/dns_records)\/batch$/.exec(path))) {
      const at = m[1]!
      const named = [...(body.deletes ?? []), ...(body.patches ?? []), ...(body.puts ?? [])]
      for (const one of named) if (!this.docs.has(`${at}/${one.id}`)) throw new Refused(404, `Record ${one.id} not found`)
      return {
        deletes: (body.deletes ?? []).map((one: Json) => { const old = this.docs.get(`${at}/${one.id}`); this.remove(`${at}/${one.id}`); return old }),
        patches: (body.patches ?? []).map((one: Json) => this.put(`${at}/${one.id}`, { ...this.docs.get(`${at}/${one.id}`), ...one })),
        puts: (body.puts ?? []).map((one: Json) => this.put(`${at}/${one.id}`, one)),
        posts: (body.posts ?? []).map((one: Json) => this.create(at, 'dns_record_id', one))
      }
    }
    if ((m = /^(.*\/storage\/kv\/namespaces\/[^/]+)\/(keys|bulk|bulk\/get|bulk\/delete|(values|metadata)\/(.+))$/.exec(path))) {
      const [, store, what, part, key] = m
      const names = () => [...this.docs.keys()].filter((known) => known.startsWith(`${store}/values/`)).map((known) => known.slice(store!.length + 8))
      if (what === 'keys') return names().filter((name) => name.startsWith(query?.prefix ?? '')).map((name) => ({ name }))
      if (part === 'metadata') return null
      if (part && method === 'PUT') return void this.put(`${store}/values/${key}`, plain(isObject(body) && 'value' in body ? body.value : body))
      if (what === 'bulk') {
        for (const one of body) this.put(`${store}/values/${one.key}`, one.value)
        return { successful_key_count: body.length, unsuccessful_keys: [] }
      }
      if (what === 'bulk/get') return { values: Object.fromEntries(body.keys.map((name: string) => [name, this.docs.get(`${store}/values/${name}`) ?? null])) }
      if (what === 'bulk/delete') {
        for (const name of body) this.remove(`${store}/values/${name}`)
        return { successful_key_count: body.length, unsuccessful_keys: [] }
      }
      return NOT_SPECIAL
    }
    if ((m = /^(.*\/workers\/workers\/([^/]+))\/versions(\/[^/]+)?$/.exec(path)) && (method === 'POST' || method === 'PATCH')) {
      const worker = this.workerNamed(m[2]!)!
      const latest = this.newest(`${m[1]}/versions`)
      if (method === 'PATCH') return this.bind(worker, body.bindings, latest.bindings, query?.deploy === true, { ...latest, ...body })
      if (!body.metadata) return this.bind(worker, body.bindings ?? [], latest.bindings, query?.deploy === true, body)
      const kept = latest.bindings.filter((one: Json) => body.metadata.keep_bindings?.includes(one.type) && !body.metadata.bindings?.some((each: Json) => each.name === one.name))
      return this.bind(worker, [...kept, ...(body.metadata.bindings ?? [])], latest.bindings, false)
    }
    if ((m = /^(.*\/workers\/scripts\/([^/]+))\/(settings|secrets|secrets-bulk|deployments)(\/([^/]+))?$/.exec(path)) && method !== 'GET') {
      const [, script, name, what, , item] = m
      const worker = this.workerNamed(name!)!
      const held = this.docs.get(`${script}/settings`)
      const now: Json[] = held.bindings
      const without = (gone: string) => now.filter((one) => one.name !== gone)
      if (what === 'settings') {
        const sent = typeof body.settings === 'string' ? JSON.parse(body.settings) : body.settings ?? body
        const { bindings, ...rest } = sent
        this.put(`${script}/settings`, { ...held, ...rest })
        this.bind(worker, bindings, now, true)
        return this.docs.get(`${script}/settings`)
      }
      if (what === 'secrets' && method === 'PUT') {
        this.bind(worker, [...without(body.name), body], now, true)
        return { name: body.name, type: body.type }
      }
      if (what === 'secrets' && method === 'DELETE') return void this.bind(worker, without(item!), now, true)
      if (what === 'secrets-bulk') {
        const secrets = Object.entries((body.secrets ?? {}) as Record<string, Json | null>)
        this.bind(worker, [...now.filter((one) => !secrets.some(([key]) => key === one.name)), ...secrets.filter(([, one]) => one).map(([key, one]) => ({ type: 'secret_text', ...one, name: key }))], now, true)
        return this.children(`${script}/secrets`)
      }
      if (what === 'deployments' && method === 'POST') {
        const parts = (body.versions as Json[]).map((one): Json => ({ ...one, doc: this.docs.get(`${worker.path}/versions/${one.version_id}`) }))
        if (parts.some((one) => !one.doc)) throw new Refused(404, 'Version not found')
        const whole = parts.find((one) => one.percentage === 100)
        if (whole) this.deploy(name!, whole.doc.bindings)
        const id = this.freshId('deployments', true)
        return this.put(`${script}/deployments/${id}`, { id, created_on: NOW, ...body })
      }
      return NOT_SPECIAL
    }
    if ((m = /^(\/zones\/[^/]+\/api_gateway)\/(operations(\/([^/]+))?(\/labels)?|labels\/(user|managed)\/([^/]+)\/resources\/operation)$/.exec(path)) && method !== 'GET') {
      const [, zone, , , second, tail, source, label] = m
      const at = `${zone}/operations`
      if (method === 'POST' && !tail && (!second || second === 'item')) {
        const save = (one: Json) => {
          const wanted = { method: one.method.toUpperCase(), host: one.host.toLowerCase(), endpoint: one.endpoint }
          const same = this.children(at).find((each) => includes(each, wanted))
          if (same) return same
          const id = this.freshId(at, true)
          return this.put(`${at}/${id}`, { operation_id: id, ...wanted, last_updated: NOW })
        }
        return Array.isArray(body) ? body.map(save) : save(body)
      }
      const change = (id: string, edit: (old: Json[]) => Json[]) => {
        const doc = this.docs.get(`${at}/${id}`)
        if (!doc) throw new Refused(404, `Operation ${id} not found`)
        const labels = edit(doc.labels ?? [])
        const { labels: _, ...rest } = doc
        return this.put(`${at}/${id}`, labels.length ? { ...rest, labels } : rest)
      }
      const known = (from: string, name: string): Json => {
        if (!this.docs.has(`${zone}/labels/${from}/${name}`)) throw new Refused(404, `Label ${name} not found`)
        return { name, source: from }
      }
      const other = (one: Json) => (old: Json) => old.name !== one.name || old.source !== one.source
      if (label) {
        const one = known(source!, label)
        const ids: string[] = body.selector.include.operation_ids
        for (const id of ids) if (!this.docs.has(`${at}/${id}`)) throw new Refused(404, `Operation ${id} not found`)
        const having = this.children(at).filter((each) => each.labels?.some((old: Json) => !other(one)(old))).map((each) => each.operation_id)
        for (const id of having) if (!ids.includes(id)) change(id, (old) => old.filter(other(one)))
        return ids.map((id) => change(id, (old) => [...old.filter(other(one)), one]))
      }
      if (second === 'labels' || tail) {
        const all = second === 'labels'
        const names = (from: string): string[] => (all ? body[from]?.labels : body[from]) ?? []
        const sent = ['user', 'managed'].flatMap((from) => names(from).map((name) => known(from, name)))
        const ids: string[] = all ? body.selector.include.operation_ids : [second!]
        const edit = (old: Json[]) => { const rest = old.filter((each) => sent.every((one) => other(one)(each))); return method === 'PUT' ? sent : method === 'DELETE' ? rest : [...rest, ...sent] }
        for (const id of ids) if (!this.docs.has(`${at}/${id}`)) throw new Refused(404, `Operation ${id} not found`)
        const done = ids.map((id) => change(id, edit))
        return all ? done : done[0]
      }
    }
    return NOT_SPECIAL
  }

  private checkBody(value: unknown): void {
    const known = JSON.stringify([...this.docs]).toLowerCase() + JSON.stringify([this.alias, this.log.map((l) => l.result)]).toLowerCase() + this.question.toLowerCase() + ACCOUNT
    const walk = (v: unknown): void => {
      if (typeof v === 'string' && isId(v) && !known.includes(v.toLowerCase())) throw new Refused(400, `Unknown identifier ${v}`)
      if (v && typeof v === 'object') Object.values(v).forEach(walk)
    }
    walk(value)
  }

  private answer(tool: Tool, path: string, args: Json): unknown {
    const { method } = tool
    const body = args.body
    if (method !== 'GET') this.checkBody(body)
    const database = this.world.sqlite?.[path.replace(/\/(query|raw|time_travel\/(bookmark|restore))$/, '')]
    if (database && /\/(query|raw)$/.test(path)) return this.sql(path.replace(/\/\w+$/, ''), args)
    if (database && path.endsWith('/bookmark')) return { bookmark: sameTime(args.query?.timestamp, database.at) ? database.bookmark : createHash('sha256').update(String(args.query?.timestamp)).digest('hex') }
    if (database && path.endsWith('/restore')) {
      const right = args.query?.bookmark ? args.query.bookmark === database.bookmark : sameTime(args.query?.timestamp, database.at)
      this.databases.delete(path.replace(/\/time_travel\/restore$/, ''))
      if (right) database.now = database.restored!
      this.docs.set(path.replace(/time_travel\/restore$/, 'restored'), { right })
      return { bookmark: args.query?.bookmark ?? database.bookmark, message: 'Database restored', previous_bookmark: createHash('sha256').update('before').digest('hex') }
    }
    const effect = this.effectFor(method, path, args)
    if (effect) {
      if (effect.error) throw new Refused(400, effect.error)
      for (const [at, doc] of Object.entries(effect.sets ?? {})) this.docs.set(at, structuredClone(doc))
      for (const at of effect.removes ?? []) this.remove(at)
      for (const [at, part] of Object.entries(effect.merges ?? {})) this.put(at, merge(this.docs.get(at), part))
      if (effect.pick) return this.picked(effect, args)
      if (effect.counted) return counts(effect.returns, share(effect.counted, body.timeframe))
      if (effect.returns !== undefined) return effect.returns
    }
    const special = this.special(method, path, args)
    if (special !== NOT_SPECIAL) return special
    const listed = this.inList(path)
    if (listed) {
      const { holder, field, id } = listed
      if (method === 'GET') return holder[field].find((one: Json) => one.id === id)
      holder[field] = method === 'DELETE' ? holder[field].filter((one: Json) => one.id !== id) : holder[field].map((one: Json) => (one.id === id ? merge(one, body) : one))
      return holder
    }
    const template = segments(tool.path)
    const item = this.itemParam(template)
    const doc = this.docs.get(path)
    const view = this.world.views?.[path]
    const within = this.world.within?.[path]
    const wrap = this.world.wrap?.[path]
    if (method === 'GET') {
      const distinct = this.world.distinct?.[path]
      if (distinct) return [...new Set([...this.docs].filter(([known]) => matches(distinct.of, known)).map(([, one]) => one.tags?.[distinct.field]).filter(Boolean))].sort()
      if (view) return this.filtered([...this.docs].filter(([known, one]) => matches(view.of, known) && (!view.where || includes(one, view.where))).map(([, one]) => one), args.query)
      if (wrap) return { [wrap]: this.filtered(this.children(path), args.query), next: null }
      if (doc !== undefined) return Array.isArray(doc) ? this.filtered(doc, args.query) : doc
      if (item) return this.filtered(this.children(path), args.query)
      if (PARAM.test(template.at(-1)!) || path.endsWith('/entrypoint')) throw new Refused(404, `${path.split('/').at(-1)} not found`)
      if (path.endsWith('/workers/scripts-search')) return [...this.docs].filter(([known, one]) => /\/workers\/workers\/[^/]+$/.test(known) && one.name.includes(args.query?.name ?? '')).map(([, one]) => ({ id: one.id, script_name: one.name }))
      const below = this.children(path)
      if (below.length || /_list$/.test(tool.name)) return this.filtered(below, args.query)
      throw new Refused(501, 'This action is not available on this account', true)
    }
    if (method === 'POST') {
      if (within) {
        const holder = this.docs.get(within.doc)
        holder[within.field] = [...(holder[within.field] ?? []), { id: createHash('sha256').update(path + this.created++).digest('hex').slice(0, 32), ...body }]
        return holder
      }
      const into = this.world.creates?.[path]
      if (into) return this.create(into, this.itemParam(this.templateOf(into)) ?? 'id', body, effect)
      // An item edited with POST, or a setting written with it.
      if (!item && isObject(doc) && isObject(body)) return this.put(path, { ...doc, ...body })
      if (!item && effect) return null
      if (!item) throw new Refused(501, 'This action is not available on this account', true)
      if (Array.isArray(body)) return body.map((one) => this.create(path, item, one, effect))
      return this.create(path, item, body, effect)
    }
    if (method === 'PUT' || method === 'PATCH') {
      const kept = isObject(doc) ? doc : {}
      const field = this.world.keyed?.[path.replace(/\/[^/]+$/, '')]
      if (field) return this.put(path, { ...kept, ...Object.fromEntries(Object.entries(body as Json).filter(([key]) => key !== field && !(key in { resource_type: 1, worker_id: 1 }))) })
      // One named item sent to its collection, such as a secret.
      if (item && doc === undefined && isObject(body) && /name$/.test(item) && typeof body.name === 'string') return this.put(`${path}/${body.name}`, { ...this.docs.get(`${path}/${body.name}`), ...body })
      // A list of items inside an object.
      const lists = item && doc === undefined && isObject(body) ? Object.values(body).filter((one) => Array.isArray(one) && one.length && one.every((each) => isObject(each) && this.docs.has(`${path}/${each.id}`))) : []
      if (lists.length === 1) return (lists[0] as Json[]).map((one) => this.put(`${path}/${one.id}`, { ...this.docs.get(`${path}/${one.id}`), ...one }))
      // A bulk edit of a collection's items, each named by its ID.
      if (item && doc === undefined && Array.isArray(body) && body.every((one) => isObject(one) && this.docs.has(`${path}/${one.id}`)))
        return body.map((one) => this.put(`${path}/${one.id}`, { ...this.docs.get(`${path}/${one.id}`), ...one }))
      if (!isObject(body)) return this.put(path, body ?? kept)
      const identity = Object.fromEntries(Object.entries(kept).filter(([key, value]) => key === 'id' || key === 'uuid' || value === path.split('/').at(-1)))
      return this.put(path, method === 'PATCH' ? merge(kept, body) : { ...identity, ...body })
    }
    if (doc === undefined && !this.exists(path) && !item) throw new Refused(404, `${path.split('/').at(-1)} not found`)
    if (item && doc === undefined) {
      const ids = [body, args.query].flatMap((v) => JSON.stringify(v ?? '').match(/[\w.-]+/g) ?? []).filter((id) => this.docs.has(`${path}/${id}`))
      if (!ids.length) throw new Refused(400, 'Name the items to delete')
      ids.forEach((id) => this.remove(`${path}/${id}`))
      return ids.map((id) => ({ id }))
    }
    this.remove(path)
    return { id: path.split('/').at(-1) }
  }

  private create(path: string, param: string, body: unknown, effect?: Effect): unknown {
    const given = isObject(body) ? body : { value: body }
    const fresh = this.freshId(path)
    // An item addressed by its name in the path is stored under the name it was given.
    const named = /(name|slug|tag|domain|hostname)$/.test(param) ? given[param] ?? given.name ?? given.hostname ?? given.domain : undefined
    const id = typeof named === 'string' ? named : fresh
    if (this.docs.has(`${path}/${id}`)) throw new Refused(409, `${id} already exists`)
    const made = { id, ...(param !== 'id' && { [param]: id }), ...given, ...effect?.adds, created_on: NOW }
    this.put(`${path}/${id}`, { ...made, ...effect?.later })
    return made
  }

  private freshId(path: string, uuid = [...this.docs.keys()].some((known) => known.startsWith(`${path}/`) && /-/.test(known.slice(path.length + 1)) && isId(known.slice(path.length + 1)))): string {
    const hex = createHash('sha256').update(`${path} ${this.created++}`).digest('hex')
    return uuid ? `${hex.slice(0, 8)}-${hex.slice(8, 12)}-4${hex.slice(13, 16)}-a${hex.slice(17, 20)}-${hex.slice(20, 32)}` : hex.slice(0, 32)
  }

  private picked({ pick, returns }: Effect, args: Json): unknown {
    const { by, list, name } = pick!
    const wanted = args.body?.[by] as string[] | undefined
    if (!wanted?.length) return returns
    const place = (one: Json) => String(name.split('.').reduce((at: any, key) => at?.[key], one)).toLowerCase()
    const fits = (one: Json) => wanted.some((each) => place(one).startsWith(each.toLowerCase()))
    const all = (returns as Json[]).flatMap((one) => one[list] as Json[])
    const none = wanted.filter((each) => !all.some((one) => place(one).startsWith(each.toLowerCase())))
    if (none.length) throw new Refused(400, `Unknown ${by}: ${none.join(', ')}`)
    return (returns as Json[]).map((one) => ({ ...one, [list]: one[list].filter(fits) }))
  }

  private templateOf(path: string): string[] {
    const parts = segments(path)
    return this.templates.find((t) => t.length === parts.length && t.every((s, i) => PARAM.test(s) || s === parts[i]) && this.itemParam(t)) ?? parts
  }

  private put(path: string, doc: unknown): unknown {
    this.docs.set(path, structuredClone(doc))
    return doc
  }

  private remove(path: string): void {
    for (const known of [...this.docs.keys()]) if (known === path || known.startsWith(`${path}/`)) this.docs.delete(known)
  }

  /** The items a query leaves, by the fields it shares with them. Text matches when it is contained. Other keys do nothing. */
  private filtered(items: any[], query: Json | undefined): any[] {
    if (!query) return items
    if (Number(query.page) > 1) return []
    return items.filter((doc) => Object.entries(query).every(([key, wanted]) => {
      if (wanted === undefined || wanted === null) return true
      if (key === 'tag' && isObject(doc?.tags)) return [wanted].flat().every((one) => hasTag(doc.tags, String(one)))
      if (key === 'id' && Array.isArray(wanted)) return wanted.includes(doc.id)
      if (typeof wanted === 'object') return true
      const text = String(wanted).replace(/^(equal|contains|starts_with|ends_with):/, '').toLowerCase()
      if (key === 'search' || key === 'q') return JSON.stringify(doc).toLowerCase().includes(text)
      const held = isObject(doc) ? doc[key] ?? doc[key.split('.')[0]!] : undefined
      return held === undefined || typeof held === 'object' || String(held).toLowerCase().includes(text)
    }))
  }
}

/** The tag filter of the tags API: `key`, `!key`, `key=a,b` and `key!=a`. */
function hasTag(tags: Json, filter: string): boolean {
  const [, not, key, , unlike, values] = /^(!?)([^=!]+)((!?)=(.*))?$/.exec(filter) ?? []
  if (!key) return true
  if (values === undefined) return key in tags !== Boolean(not)
  return values.split(',').includes(tags[key]) !== Boolean(unlike)
}

/** A merge patch: objects are merged, null removes a field, and anything else replaces. */
function merge(old: any, part: any): any {
  if (!isObject(part)) return part
  const out: Json = { ...(isObject(old) ? old : {}) }
  for (const [key, value] of Object.entries(part)) if (value === null) delete out[key]; else out[key] = merge(out[key], value)
  return out
}

/** A secret's value or a database's password can be set and not read, and a signing key is shown when it is made. */
function hideSecrets(value: any, read: boolean, field = ''): any {
  if (Array.isArray(value)) return value.map((one) => hideSecrets(one, read))
  if (!isObject(value)) return value
  return Object.fromEntries(Object.entries(value).filter(([key]) => !(key === 'password' && field === 'origin') && !(key === 'text' && value.type === 'secret_text') && !(read && (key === 'pem' || key === 'jwk'))).map(([key, one]) => [key, hideSecrets(one, read, key)]))
}

/** The part of the day's counts that a timeframe gets: 1 for the day itself, give or take two hours at each end. */
function share([start, end]: [number, number], { from = start, to = end }: { from?: number; to?: number } = {}): number {
  const slack = 2 * 3_600_000
  if (Math.abs(from - start) <= slack && Math.abs(to - end) <= slack) return 1
  return Math.max(0, Math.min(to, end) - Math.max(from, end - 7 * (end - start))) / (end - start)
}

function counts(value: any, part: number): any {
  if (Array.isArray(value)) return value.map((one) => counts(one, part)).filter((one) => !(isObject(one) && (one.count === 0 || one.value === 0)))
  if (typeof value === 'number') return Math.round(value * part)
  return isObject(value) ? Object.fromEntries(Object.entries(value).map(([key, one]) => [key, counts(one, part)])) : value
}

/** Text sent as it is, or as a file with content. */
const plain = (value: any) => (isObject(value) && 'content' in value ? value.content : value)
/** A time with no zone is taken as UTC. */
const time = (text: string) => Date.parse(/T.*(Z|[+-]\d\d:?\d\d)$/i.test(text) ? text : `${text}Z`)
const sameTime = (given: unknown, wanted: string | undefined) => typeof given === 'string' && time(given) === time(wanted ?? '')

/** Whether a value has a part: every field of an object, every item of a list, and otherwise the same value. */
export function includes(value: any, part: any): boolean {
  if (Array.isArray(part)) return Array.isArray(value) && part.every((one) => value.some((each) => includes(each, one)))
  if (isObject(part)) return isObject(value) && Object.entries(part).every(([key, one]) => includes(value[key], one))
  return String(value).toLowerCase() === String(part).toLowerCase()
}

/** Whether a path fits a pattern in which `*` stands for one segment. */
export function matches(pattern: string, path: string): boolean {
  const want = segments(pattern), have = segments(path)
  return want.length === have.length && want.every((segment, i) => segment === '*' || segment === have[i])
}

/** Fills in `$2.id` and the like in a scripted call: field `id` of the second call's result. `$2.0.id` reads a list. */
export function fill(value: any, results: unknown[]): any {
  if (typeof value === 'string') {
    const whole = /^\$(\d+)\.([\w.-]+)$/.exec(value)
    return whole ? whole[2]!.split('.').reduce((at: any, key) => at?.[key], results[Number(whole[1]) - 1]) : value
  }
  if (Array.isArray(value)) return value.map((one) => fill(one, results))
  if (isObject(value)) return Object.fromEntries(Object.entries(value).map(([key, one]) => [key, fill(one, results)]))
  return value
}
