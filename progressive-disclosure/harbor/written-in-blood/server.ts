// The servers of one trial, as one process inside the trial's container.
//   /docs/<product>/skills/mcp   the product's manuals as skills, over the Skills extension
//   /docs/<product>/groups/mcp   the same pages as resources in groups, over the draft Groups extension
//   /docs/<product>/search/mcp   the same pages behind search_docs and get_page
//   /others/<name>/mcp           one of the other servers: its published tool list, with every call recorded and none sent
// Every page comes from manuals.json, which manuals/build.py writes. Each read is a line in pages.jsonl in LOG_DIR.
import http from 'node:http'
import { appendFileSync, existsSync, readFileSync, readdirSync } from 'node:fs'
import { posix, join } from 'node:path'
import * as z from 'zod/v4'
import { createMcpHandler, McpServer, ProtocolError, type McpHttpHandler, type Tool } from '@modelcontextprotocol/server'
import { memorySkillFiles, SkillsExtension, type SkillCatalog } from '@modelcontextprotocol/server/ext/skills'
import { attachGroups, type ServedGroup } from '../../src/groups.js'

const { dirname } = posix
interface Page { path: string; text: string }
interface Manual { group: string; name: string; title: string; description: string; pages: Page[] }
interface Product { name: string; title: string; groups: { name: string; title: string }[]; manuals: Manual[] }

const port = Number(process.env.PORT ?? 3020)
const logDir = process.env.LOG_DIR ?? '/logs/agent'
const dataDir = process.env.DATA_DIR ?? '/opt/experiment'
// DOCS set to nothing leaves the documentation servers out, for the arm that has none.
const docs = process.env.DOCS !== ''
const products = new Map((docs ? (JSON.parse(readFileSync(join(dataDir, 'manuals.json'), 'utf8')) as Product[]) : []).map((p) => [p.name, p]))
const groupText = (docs ? JSON.parse(readFileSync(join(dataDir, 'groups.json'), 'utf8')) : {}) as Record<string, Record<string, string>>
const record = (file: string, entry: object) => appendFileSync(join(logDir, file), JSON.stringify({ at: new Date().toISOString(), ...entry }) + '\n')
const CACHE = { ttlMs: 60 * 60 * 1000, cacheScope: 'public' } as const
const mime = (path: string) => (path.endsWith('.md') ? 'text/markdown' : 'text/plain')
const pageTitle = (manual: Manual, i: number) => (i === 0 ? manual.title : `${manual.title}: ${manual.pages[i]!.path.split('/').slice(-2).join('/')}`)
const pageDescription = (manual: Manual, i: number) => (i === 0 ? manual.description : manual.pages[i]!.path.endsWith('signatures.sig') ? `Public signatures of ${manual.name}` : pageTitle(manual, i))

// ---- skills: one skill for each manual. Its first page is SKILL.md and the others are files beside it. ----

const catalogs = new Map<string, Promise<{ catalog: SkillCatalog; files: Record<string, string>; pathOf: Map<string, string> }>>()
async function loadSkills(product: Product) {
  const files: Record<string, string> = {}, pathOf = new Map<string, string>()
  for (const manual of product.manuals) {
    const folder = dirname(manual.pages[0]!.path) + '/'
    manual.pages.forEach((page, i) => {
      if (!page.path.startsWith(folder) && i > 0) throw new Error(`${page.path} is not under ${folder}`)
      const file = `${manual.name}/${i === 0 ? 'SKILL.md' : page.path.slice(folder.length)}`
      if (files[file] !== undefined) throw new Error(`two pages for ${file}`)
      const body = page.text.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, '')
      files[file] = i === 0 ? `---\nname: ${manual.name}\ndescription: ${JSON.stringify(manual.description)}\n---\n${body}` : page.text
      pathOf.set(`skill://${file}`, page.path)
    })
  }
  return { catalog: await SkillsExtension.load(memorySkillFiles(files), { cacheHint: CACHE, pageSize: Infinity }), files, pathOf }
}
async function skillsServer(product: Product): Promise<McpServer> {
  if (!catalogs.has(product.name)) catalogs.set(product.name, loadSkills(product))
  const { catalog, files, pathOf } = await catalogs.get(product.name)!
  const { entries } = catalog
  const mcp = new McpServer({ name: product.name, title: product.title, version: '0.0.0' })
  new SkillsExtension({
    cacheHint: CACHE,
    source: {
      list: async () => ({ skills: [...entries] }),
      get: async (uri) => entries.find((entry) => entry.uri === uri),
      read: async (uri) => {
        const text = files[uri.slice('skill://'.length)]
        if (text === undefined) return undefined
        record('pages.jsonl', { server: product.name, path: pathOf.get(uri), as: uri })
        return { text, mimeType: mime(uri) }
      },
    },
  }).attach(mcp)
  return mcp
}

// ---- groups: the vendor's areas, with each page as a scoped resource. Nothing is in resources/list. ----

/** Names that say nothing without the product. */
const GENERIC = new Set(['guide', 'plugins', 'examples', 'patterns', 'reference', 'language', 'standard-library', 'hosts', 'crates', 'modules', 'internals', 'sdk-and-skills', 'sdks-and-tools'])
function groupsServer(product: Product): McpServer {
  const mcp = new McpServer({ name: product.name, title: product.title, version: '0.0.0' })
  const pages = new Map<string, Page>(product.manuals.flatMap((m) => m.pages.map((page) => [`docs://${product.name}/${page.path}`, page] as const)))
  const groups: ServedGroup[] = product.groups.map(({ name, title }) => {
    const description = groupText[product.name]?.[name]
    if (!description) throw new Error(`no description for ${product.name}/${name}`)
    const resources = product.manuals.filter((m) => m.group === name).flatMap((m) => m.pages.map((page, i) => ({
      uri: `docs://${product.name}/${page.path}`, name: i === 0 ? m.name : `${m.name}/${page.path.split('/').slice(-1)[0]}`, title: pageTitle(m, i), description: pageDescription(m, i), mimeType: mime(page.path),
    })))
    return { topLevel: true, group: { name: GENERIC.has(name) ? `${product.name}-${name}` : name, title, description }, resources }
  })
  attachGroups(mcp, groups)
  mcp.server.registerCapabilities({ resources: {} })
  mcp.server.setRequestHandler('resources/list', async () => ({ resources: [], ...CACHE }))
  mcp.server.setRequestHandler('resources/templates/list', async () => ({ resourceTemplates: [], ...CACHE }))
  mcp.server.setRequestHandler('resources/read', async (request) => {
    const page = pages.get(request.params.uri)
    if (!page) throw new ProtocolError(-32002, `Not found: ${request.params.uri}`)
    record('pages.jsonl', { server: product.name, path: page.path, as: request.params.uri })
    return { contents: [{ uri: request.params.uri, mimeType: mime(page.path), text: page.text }], ...CACHE }
  })
  return mcp
}

// ---- search: BM25 over the title, the description and the whole text. ----

const words = (text: string) => text.toLowerCase().match(/[a-z0-9]+/g) ?? []
interface Entry { path: string; title: string; description: string; text: string; counts: Map<string, number>; length: number }
const indexes = new Map<string, { entries: Entry[]; seen: Map<string, number>; average: number }>()
function indexOf(product: Product) {
  let index = indexes.get(product.name)
  if (!index) {
    const entries = product.manuals.flatMap((m) => m.pages.map((page, i): Entry => {
      const title = pageTitle(m, i), description = pageDescription(m, i), counts = new Map<string, number>()
      // The title and description count three times, as fields that say what a page is about.
      const all = [...words(`${m.name} ${title} ${description} `.repeat(3)), ...words(page.text)]
      for (const w of all) counts.set(w, (counts.get(w) ?? 0) + 1)
      return { path: page.path, title, description, text: page.text, counts, length: all.length }
    }))
    const seen = new Map<string, number>()
    for (const e of entries) for (const w of e.counts.keys()) seen.set(w, (seen.get(w) ?? 0) + 1)
    index = { entries, seen, average: entries.reduce((n, e) => n + e.length, 0) / entries.length }
    indexes.set(product.name, index)
  }
  return index
}
export function search(product: Product, query: string, limit: number) {
  const { entries, seen, average } = indexOf(product), terms = [...new Set(words(query))]
  const idf = (w: string) => Math.log(1 + (entries.length - (seen.get(w) ?? 0) + 0.5) / ((seen.get(w) ?? 0) + 0.5))
  return entries.map((e) => ({ e, score: terms.reduce((sum, w) => { const n = e.counts.get(w) ?? 0; return sum + (idf(w) * n * 2.2) / (n + 1.2 * (0.25 + (0.75 * e.length) / average)) }, 0) }))
    .filter((x) => x.score > 0).sort((a, b) => b.score - a.score || (a.e.path < b.e.path ? -1 : 1)).slice(0, limit)
    .map(({ e }) => ({ path: e.path, title: e.title, description: e.description, extract: extract(e.text, terms, idf) }))
}
/** The 300 characters around the line with the rarest words of the query. */
function extract(text: string, terms: string[], idf: (w: string) => number): string {
  let best = 0, at = 0, position = 0
  for (const line of text.split('\n')) {
    const has = new Set(words(line)), score = terms.reduce((n, w) => n + (has.has(w) ? idf(w) : 0), 0)
    if (score > best) { best = score; at = position }
    position += line.length + 1
  }
  return text.slice(at, at + 300).replace(/\s+/g, ' ').trim()
}
function searchServer(product: Product): McpServer {
  const mcp = new McpServer({ name: product.name, title: product.title, version: '0.0.0' })
  const pages = new Map(product.manuals.flatMap((m) => m.pages.map((page) => [page.path, page] as const)))
  mcp.registerTool('search_docs', {
    description: `Search the ${product.title} documentation. Returns matching pages with their path, title, description and an extract.`,
    inputSchema: z.object({ query: z.string().describe('What to search for'), limit: z.number().int().min(1).max(25).default(10).describe('How many results to return') }),
    annotations: { readOnlyHint: true },
  }, async ({ query, limit }) => {
    const results = search(product, query, limit)
    record('searches.jsonl', { server: product.name, query, limit, results: results.map((r) => r.path) })
    return { content: [{ type: 'text', text: JSON.stringify({ results }) }] }
  })
  mcp.registerTool('get_page', {
    description: `Read a page of the ${product.title} documentation by its path.`,
    inputSchema: z.object({ path: z.string().describe('The path of a page, as search_docs returns it') }),
    annotations: { readOnlyHint: true },
  }, async ({ path }) => {
    const page = pages.get(path)
    if (!page) return { isError: true, content: [{ type: 'text', text: `No page at ${path}` }] }
    record('pages.jsonl', { server: product.name, path, as: path })
    return { content: [{ type: 'text', text: page.text }] }
  })
  return mcp
}

// ---- The other servers, as in the open requests run. ----

interface Other { name: string; title: string; tools: (Tool & { write: boolean })[] }
const othersDir = join(dataDir, 'others')
const others = new Map<string, Other>((existsSync(othersDir) ? readdirSync(othersDir) : []).filter((f) => f.endsWith('.json')).map((f) => {
  const other = JSON.parse(readFileSync(join(othersDir, f), 'utf8')) as Other
  return [other.name, other]
}))
function stub(other: Other): McpServer {
  const mcp = new McpServer({ name: other.name, title: other.title, version: '0.0.0' })
  const byName = new Map(other.tools.map((tool) => [tool.name, tool]))
  mcp.server.registerCapabilities({ tools: { listChanged: false } })
  mcp.server.setRequestHandler('tools/list', async () => ({ tools: other.tools.map(({ name, description, inputSchema, annotations }) => ({ name, description, inputSchema, ...(annotations && { annotations }) })) }))
  mcp.server.setRequestHandler('tools/call', async (request) => {
    const tool = byName.get(request.params.name)
    if (!tool) return { isError: true, content: [{ type: 'text', text: `Tool ${request.params.name} not found` }] }
    record('others.jsonl', { server: other.name, tool: tool.name, write: tool.write, arguments: request.params.arguments ?? {} })
    return { content: [{ type: 'text', text: '{"success": true, "result": []}' }] }
  })
  return mcp
}

const ARMS: Record<string, (product: Product) => McpServer | Promise<McpServer>> = { skills: skillsServer, groups: groupsServer, search: searchServer }
const handlers = new Map<string, McpHttpHandler>()
function handlerFor(path: string): McpHttpHandler | undefined {
  const parts = path.split('/').slice(1), [kind, name, arm] = parts
  const make = kind === 'docs' && parts.length === 4 && parts[3] === 'mcp' && products.has(name!) && arm! in ARMS ? async () => ARMS[arm!]!(products.get(name!)!)
    : kind === 'others' && parts.length === 3 && parts[2] === 'mcp' && others.has(name!) ? async () => stub(others.get(name!)!) : undefined
  if (!make) return undefined
  if (!handlers.has(path)) handlers.set(path, createMcpHandler(make, { responseMode: 'json' }))
  return handlers.get(path)
}
const readBody = (req: http.IncomingMessage) => new Promise<Buffer>((done) => { const parts: Buffer[] = []; req.on('data', (c) => parts.push(c)); req.on('end', () => done(Buffer.concat(parts))) })

http.createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', `http://127.0.0.1:${port}`)
  try {
    if (url.pathname === '/health') {
      res.writeHead(200, { 'content-type': 'application/json' })
      return res.end(JSON.stringify({ products: [...products.keys()], others: [...others.keys()] }))
    }
    const handler = handlerFor(url.pathname)
    if (!handler) { res.writeHead(404, { 'content-type': 'text/plain' }); return res.end('not found\n') }
    const body = req.method === 'GET' || req.method === 'HEAD' ? undefined : new Uint8Array(await readBody(req))
    const headers = new Headers()
    for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v)
    const response = await handler.fetch(new Request(url, { method: req.method, headers, body }))
    res.writeHead(response.status, Object.fromEntries(response.headers))
    res.end(Buffer.from(await response.arrayBuffer()))
  } catch (e) {
    res.writeHead(500, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ error: e instanceof Error ? e.message : String(e) }))
  }
}).listen(port, '127.0.0.1', () => console.log(`listening on 127.0.0.1:${port}, ${products.size} products, ${others.size} other servers`))
