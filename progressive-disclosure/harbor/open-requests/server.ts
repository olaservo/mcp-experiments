// The servers of one trial, as one process inside the trial's container.
//   /cloudflare/flat/mcp         every Cloudflare tool in tools/list, no instructions
//   /cloudflare/opt2-rec/mcp     the rewritten groups build, no instructions
//   /cloudflare/flat-listed/mcp  flat, with the groups' names and descriptions as the server's instructions
//   /others/<name>/mcp           one of the other servers: its published tool list, with every call recorded and none sent
// Cloudflare tool calls go to the real API on the eval account. The token comes from the environment and each request is
// written to calls.jsonl in LOG_DIR. Without a token, calls are dry runs, for checks that need no account.
import http from 'node:http'
import { appendFileSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { createMcpHandler, McpServer, type CallToolResult, type McpHttpHandler, type Tool } from '@modelcontextprotocol/server'
import { createServer, groupListing, type Execute, type Variant } from '../../src/variants.js'
import { buildRequest } from '../../src/vendor/forge/_/tool.js'
import { forgeToolsByName } from '../../src/catalog.js'
import { API_BASE, Cf, loadCreds } from '../../scripts/real/cf.js'

const port = Number(process.env.PORT ?? 3020)
const logDir = process.env.LOG_DIR ?? '/logs/agent'
const othersDir = process.env.OTHERS_DIR ?? '/opt/experiment/others'
const RESULT_CAP = 40_000
if (forgeToolsByName.size < 3000 && !process.env.ALLOW_SUBSET) throw new Error(`the catalog has ${forgeToolsByName.size} tools; build with npm run vendor:full`)

const live = Boolean(process.env.CLOUDFLARE_EVAL_API_TOKEN)
const creds = live ? loadCreds() : undefined
if (creds) await new Cf(creds).verifyEvalAccount()
const record = (file: string, entry: object) => appendFileSync(join(logDir, file), JSON.stringify({ at: new Date().toISOString(), ...entry }) + '\n')

const execute: Execute | undefined = creds && (async (tool, args) => {
  // The token reaches only the eval account; the path is set to it as well, so no call can name another account.
  // A tool without the account in its path gets the arguments as sent: buildRequest rejects a `path` it does not take.
  const withAccount = tool.path.includes('{account_id}') ? { ...args, path: { ...((args.path as object) ?? {}), account_id: creds.accountId } } : args
  const base = { tool: tool.name, method: tool.method }
  let request
  try {
    request = buildRequest(tool, withAccount, API_BASE)
  } catch (e) {
    const message = e instanceof Error ? e.message : String(e)
    record('calls.jsonl', { ...base, path: tool.path, query: '', status: 0, retries: 0, error: message })
    return { isError: true, content: [{ type: 'text', text: message }] }
  }
  const url = new URL(request.url)
  let body: unknown = request.body
  try { if (typeof body === 'string') body = JSON.parse(body) } catch { /* raw body */ }
  let res: Response, retries = 0
  for (;; retries++) {
    res = await fetch(request.url, { method: request.method, headers: { ...request.headers, authorization: `Bearer ${creds.token}` }, body: request.body })
    if (res.status !== 429 || retries >= 5) break
    await new Promise((r) => setTimeout(r, 1000 * Number(res.headers.get('retry-after') ?? 2 ** retries * 5)))
  }
  const text = await res.text()
  record('calls.jsonl', { ...base, path: url.pathname.replace('/client/v4', ''), query: url.search, body, status: res.status, retries })
  const result: CallToolResult = { content: [{ type: 'text', text: text.length > RESULT_CAP ? text.slice(0, RESULT_CAP) + `\n[truncated: ${text.length} characters]` : text }] }
  if (res.status >= 400) result.isError = true
  return result
})

interface Other { name: string; title: string; tools: (Tool & { write: boolean })[] }
const others = new Map<string, Other>(readdirSync(othersDir).filter((f) => f.endsWith('.json')).map((f) => {
  const other = JSON.parse(readFileSync(join(othersDir, f), 'utf8')) as Other
  return [other.name, other]
}))

/** One of the other servers. It lists the tools its real server publishes, records each call and sends nothing anywhere. */
function stub(other: Other): McpServer {
  const mcp = new McpServer({ name: other.name, title: other.title, version: '0.0.0' })
  const byName = new Map(other.tools.map((tool) => [tool.name, tool]))
  mcp.server.registerCapabilities({ tools: { listChanged: false } })
  mcp.server.setRequestHandler('tools/list', async () => ({
    tools: other.tools.map(({ name, description, inputSchema, annotations }) => ({ name, description, inputSchema, ...(annotations && { annotations }) })),
  }))
  mcp.server.setRequestHandler('tools/call', async (request) => {
    const tool = byName.get(request.params.name)
    if (!tool) return { isError: true, content: [{ type: 'text', text: `Tool ${request.params.name} not found` }] }
    record('others.jsonl', { server: other.name, tool: tool.name, write: tool.write, arguments: request.params.arguments ?? {} })
    return { content: [{ type: 'text', text: '{"success": true, "result": []}' }] }
  })
  return mcp
}

const CLOUDFLARE: Record<string, () => Promise<McpServer>> = {
  flat: () => createServer('flat', execute, { instructions: null }),
  'opt2-rec': () => createServer('opt2-rec', execute, { instructions: null }),
  'flat-listed': () => createServer('flat', execute, { instructions: groupListing('opt2-rec' satisfies Variant) }),
}
const handlers = new Map<string, McpHttpHandler>()
function handlerFor(path: string): McpHttpHandler | undefined {
  const [, kind, name, tail] = path.split('/')
  const make = tail !== 'mcp' ? undefined : kind === 'cloudflare' ? CLOUDFLARE[name!] : kind === 'others' && others.has(name!) ? async () => stub(others.get(name!)!) : undefined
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
      return res.end(JSON.stringify({ live, tools: forgeToolsByName.size, others: [...others.keys()] }))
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
}).listen(port, '127.0.0.1', () => console.log(`listening on 127.0.0.1:${port}, ${forgeToolsByName.size} Cloudflare tools, ${others.size} other servers, ${live ? 'real calls' : 'dry runs'}`))
