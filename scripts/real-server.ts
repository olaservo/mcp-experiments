// Serves the demo variants over HTTP on Node, with tool calls sent to the Cloudflare API on the eval account instead of
// returned as dry runs. For the real-execution runs only: it holds the eval token, so it listens on localhost.
// Run `npm run vendor:full` first for the 3,036-tool catalog.
//   POST /trial {"id": "..."}   labels the calls that follow, for the runner
//   GET  /calls?trial=<id>      the requests sent for that trial: tool, method, path, body, status, retries
//   POST /prepare {"task", "trial"}  resets the account, seeds the task, and labels the calls that follow
//   POST /score {"trial", "replies", "turn"?}  checks the end state and the trial's calls; returns the result. With turn,
//                                    runs the checks a multi-turn task makes right after that turn.
//   /<variant>/mcp              MCP, as src/index.ts serves it
// Every call's path.account_id is set to the eval account, whatever the model sent.
// Usage: tsx scripts/real-server.ts [--port 3020] [--log results/real/.calls/<name>.jsonl]
import http from 'node:http'
import { appendFileSync, mkdirSync } from 'node:fs'
import { dirname } from 'node:path'
import { createMcpHandler, type McpHttpHandler, type CallToolResult } from '@modelcontextprotocol/server'
import { createServer, isVariant, type Execute, type Variant } from '../src/variants.js'
import { buildRequest } from '../src/vendor/forge/_/tool.js'
import { forgeToolsByName } from '../src/catalog.js'
import { readFileSync } from 'node:fs'
import { API_BASE, Cf, loadCreds } from './real/cf.js'
import { reset, seed, type Refs, type Task } from './real/state.js'
import { runChecks, type Call } from './real/checks.js'

const arg = (name: string) => { const i = process.argv.indexOf(`--${name}`); return i > 0 ? process.argv[i + 1] : undefined }
const port = Number(arg('port') ?? 3020)
const logPath = arg('log')
if (forgeToolsByName.size < 3000) console.warn(`warning: the catalog has ${forgeToolsByName.size} tools; npm run vendor:full gives the full 3,036`)
const creds = loadCreds()
const cf = new Cf(creds)
await cf.verifyEvalAccount()
const tasks = JSON.parse(readFileSync(new URL('../tasks/real-tasks.json', import.meta.url), 'utf8')) as Task[]
const refsByTrial = new Map<string, { task: Task; refs: Refs }>()
const RESULT_CAP = 40_000

interface Logged { trial: string; at: string; tool: string; method: string; path: string; query: string; body?: unknown; status: number; retries: number; error?: string }
let trial = 'none'
const calls = new Map<string, Logged[]>()
function record(entry: Logged) {
  if (!calls.has(entry.trial)) calls.set(entry.trial, [])
  calls.get(entry.trial)!.push(entry)
  if (logPath) { mkdirSync(dirname(logPath), { recursive: true }); appendFileSync(logPath, JSON.stringify(entry) + '\n') }
}

const execute: Execute = async (tool, args) => {
  // The token reaches only the eval account; the path is set to it as well, so no call can name another account.
  const withAccount = { ...args, path: { ...((args.path as object) ?? {}), ...(tool.path.includes('{account_id}') && { account_id: creds.accountId }) } }
  const base = { trial, at: new Date().toISOString(), tool: tool.name, method: tool.method }
  let request
  try {
    request = buildRequest(tool, withAccount, API_BASE)
  } catch (e) {
    const message = e instanceof Error ? e.message : String(e)
    record({ ...base, path: tool.path, query: '', status: 0, retries: 0, error: message })
    return { isError: true, content: [{ type: 'text', text: message }] }
  }
  const url = new URL(request.url)
  let body: unknown = request.body
  try { if (typeof body === 'string') body = JSON.parse(body) } catch { /* raw body */ }
  let res: Response | undefined, retries = 0
  for (;; retries++) {
    res = await fetch(request.url, { method: request.method, headers: { ...request.headers, authorization: `Bearer ${creds.token}` }, body: request.body })
    if (res.status !== 429 || retries >= 5) break
    await new Promise((r) => setTimeout(r, 1000 * Number(res!.headers.get('retry-after') ?? 2 ** retries * 5)))
  }
  const text = await res.text()
  record({ ...base, path: url.pathname.replace('/client/v4', ''), query: url.search, body, status: res.status, retries })
  const shown = text.length > RESULT_CAP ? text.slice(0, RESULT_CAP) + `\n[truncated: ${text.length} characters]` : text
  const result: CallToolResult = { content: [{ type: 'text', text: shown }] }
  if (res.status >= 400) result.isError = true
  return result
}

const handlers = new Map<Variant, McpHttpHandler>()
const handlerFor = (variant: Variant) => {
  if (!handlers.has(variant)) handlers.set(variant, createMcpHandler(() => createServer(variant, execute), { responseMode: 'json' }))
  return handlers.get(variant)!
}

const readBody = (req: http.IncomingMessage) => new Promise<Buffer>((done) => { const parts: Buffer[] = []; req.on('data', (c) => parts.push(c)); req.on('end', () => done(Buffer.concat(parts))) })

http.createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', `http://localhost:${port}`)
  const send = (status: number, text: string, type = 'application/json') => { res.writeHead(status, { 'content-type': type }); res.end(text) }
  try {
    if (url.pathname === '/trial' && req.method === 'POST') {
      trial = JSON.parse((await readBody(req)).toString()).id
      return send(200, JSON.stringify({ trial }))
    }
    if (url.pathname === '/prepare' && req.method === 'POST') {
      const { task: id, trial: label } = JSON.parse((await readBody(req)).toString())
      const task = tasks.find((t) => t.id === id)
      if (!task) return send(404, JSON.stringify({ error: `no task ${id}` }))
      trial = 'preparing'
      await reset(cf)
      refsByTrial.set(label, { task, refs: await seed(cf, task) })
      trial = label
      return send(200, JSON.stringify({ trial }))
    }
    if (url.pathname === '/score' && req.method === 'POST') {
      const { trial: label, reply, replies, turn } = JSON.parse((await readBody(req)).toString())
      const prepared = refsByTrial.get(label)
      if (!prepared) return send(404, JSON.stringify({ error: `trial ${label} was not prepared` }))
      const logged = (calls.get(label) ?? []) as unknown as Call[]
      return send(200, JSON.stringify(await runChecks(cf, prepared.task, prepared.refs, replies ?? reply, { calls: logged, turn })))
    }
    if (url.pathname === '/calls') return send(200, JSON.stringify(calls.get(url.searchParams.get('trial') ?? trial) ?? []))
    const match = /^\/([a-z0-9-]+)\/mcp$/.exec(url.pathname)
    if (!match || !isVariant(match[1]!)) return send(404, 'not found\n', 'text/plain')
    const body = req.method === 'GET' || req.method === 'HEAD' ? undefined : new Uint8Array(await readBody(req))
    const headers = new Headers()
    for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v)
    const response = await handlerFor(match[1] as Variant).fetch(new Request(url, { method: req.method, headers, body }))
    res.writeHead(response.status, Object.fromEntries(response.headers))
    res.end(Buffer.from(await response.arrayBuffer()))
  } catch (e) {
    send(500, JSON.stringify({ error: e instanceof Error ? e.message : String(e) }))
  }
}).listen(port, '127.0.0.1', () => console.log(`real-execution server on http://127.0.0.1:${port}/<variant>/mcp, ${forgeToolsByName.size} tools`))
