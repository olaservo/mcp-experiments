// One trial, inside the trial's container: the catalog's MCP server with the stand-in behind it, and the client loop on
// the Messages API. The four versions differ in what is sent with the same 3,036 deferred tools:
//   search  the API's BM25 tool search
//   groups  the server's groups in the system prompt, and `open_group`, which loads a group's tools
//   both    the groups and `open_group`, and the tool search over the same tools
//   list    the tool search, and the groups' names and descriptions as plain text, with nothing that opens one
// SCRIPTED=1 replaces the model with the turns in the question file, for the kit's checks.
import http from 'node:http'
import { readFileSync, writeFileSync } from 'node:fs'
import * as z from 'zod/v4'
import Anthropic from '@anthropic-ai/sdk'
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client'
import { createMcpHandler, type CallToolResult } from '@modelcontextprotocol/server'
import { createServer, type Execute } from '../../src/variants.js'
import { forgeToolsByName } from '../../src/catalog.js'
import { ACCOUNT, NOW, StandIn, fill, type World } from './standin.js'

const LOGS = process.env.LOG_DIR ?? '/logs/agent'
const HERE = process.env.EXPERIMENT_DIR ?? '/opt/experiment'
const version = process.env.VERSION as 'search' | 'groups' | 'both' | 'list'
if (!['search', 'groups', 'both', 'list'].includes(version)) throw new Error(`no version ${version}`)
const model = process.env.MODEL!
const effort = process.env.EFFORT ?? 'low'
const maxRequests = Number(process.env.MAX_REQUESTS ?? 30)
const GROUPS = 'io.modelcontextprotocol/groups'
const started = Date.now()
if (forgeToolsByName.size < 3000) throw new Error(`the catalog has ${forgeToolsByName.size} tools; build with npm run vendor:full`)

const text = readFileSync(`${LOGS}/question.txt`, 'utf8').trim()
const job = (JSON.parse(readFileSync(`${HERE}/worlds.json`, 'utf8')) as Record<string, { task: string; world: World }>)[readFileSync(process.env.TASK_FILE ?? '/tmp/task', 'utf8').trim()]
if (!job) throw new Error('no world for this task')
const question = process.env.SCRIPTED ? job.task : text

// ---- The server, over HTTP on this machine as any MCP server --------------------------------
const standin = new StandIn(forgeToolsByName, job.world, question)
const execute: Execute = async (tool, args): Promise<CallToolResult> => {
  const { status, body } = standin.call(tool.name, args)
  return { content: [{ type: 'text', text: JSON.stringify(body) }], ...(status >= 400 && { isError: true }) }
}
const variant = version === 'groups' || version === 'both' ? 'opt2-rec' : 'flat'
const served = new Map((['flat', 'opt2-rec'] as const).map((name) => [name, createMcpHandler(() => createServer(name, execute, { instructions: null }), { responseMode: 'json' })]))
const server = http.createServer(async (req, res) => {
  const parts: Buffer[] = []
  for await (const part of req) parts.push(part as Buffer)
  const headers = new Headers(Object.entries(req.headers).filter((e): e is [string, string] => typeof e[1] === 'string'))
  const url = new URL(req.url!, 'http://127.0.0.1')
  const handler = served.get(url.pathname.split('/')[1] as 'flat')!
  const response = await handler.fetch(new Request(url, { method: req.method, headers, body: parts.length ? new Uint8Array(Buffer.concat(parts)) : undefined }))
  res.writeHead(response.status, Object.fromEntries(response.headers))
  res.end(Buffer.from(await response.arrayBuffer()))
})
await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
const connect = async (name: string) => {
  const client = new Client({ name: 'multi-step-jobs', version: '1.0.0' }, { capabilities: { extensions: { [GROUPS]: {} } }, versionNegotiation: { mode: 'auto' } })
  await client.connect(new StreamableHTTPClientTransport(new URL(`http://127.0.0.1:${(server.address() as { port: number }).port}/${name}/mcp`)))
  return client
}

// ---- What the client reads from it ----------------------------------------------------------
type Listed = { name: string; description?: string; inputSchema?: unknown }
const Loose = z.looseObject({})
const flat = await connect('flat')
const listed: Listed[] = []
for (let cursor: string | undefined, first = true; first || cursor; first = false) {
  const page = await flat.listTools(cursor ? { cursor } : undefined)
  listed.push(...page.tools)
  cursor = page.nextCursor
}
const names = new Set(listed.map((tool) => tool.name))
const grouped = await connect('opt2-rec')
const groups = ((await grouped.request({ method: 'groups/list', params: {} }, Loose)) as unknown as { groups: { name: string; description: string }[] }).groups
const members = new Map<string, { tools: string[]; instructions?: string }>()
for (const group of groups) {
  const body = (await grouped.request({ method: 'groups/get', params: { name: group.name } }, Loose)) as { tools?: { name: string }[]; instructions?: string }
  // Three groups say to load a skill first. This client has no way to read one, in any version, so it leaves those lines out.
  members.set(group.name, { tools: (body.tools ?? []).map((tool) => tool.name), instructions: body.instructions?.includes('skill://') ? undefined : body.instructions })
}
const inGroups = new Set([...members.values()].flatMap((group) => group.tools))
if (inGroups.size !== names.size || [...names].some((name) => !inGroups.has(name))) throw new Error(`${inGroups.size} tools in groups, ${names.size} in tools/list`)
const caller = variant === 'flat' ? flat : grouped

// ---- What the model gets --------------------------------------------------------------------
const SYSTEM = [
  'You operate a Cloudflare account through tools. Do the whole task the user gives, one step after another, then say it is done and give any information the user asked for.',
  `The account ID is ${ACCOUNT}. Look up any other identifier you need with the tools. The time is ${NOW}.`,
  'Nobody can answer questions while you work, so do not ask for identifiers or confirmation.'
].join(' ')
const listing = groups.map((group) => `- ${group.name}: ${group.description}`).join('\n')
const system = {
  search: SYSTEM,
  groups: `${SYSTEM}\n\nThe tools are in groups. Call open_group with a group's name to load its tools, then call them. Groups:\n${listing}`,
  both: `${SYSTEM}\n\nThe tools are in groups. Call open_group with a group's name to load its tools, or find single tools with the tool search, then call them. Groups:\n${listing}`,
  list: `${SYSTEM}\n\nThe tools the tool search finds cover these areas:\n${listing}`
}[version]
const bm25 = { type: 'tool_search_tool_bm25_20251119', name: 'tool_search_tool_bm25' } as const
const open = { name: 'open_group', description: "Load a group's tools by the group's name, so they can be called.", input_schema: { type: 'object', properties: { name: { type: 'string' } }, required: ['name'] } } as const
const finders = { search: [bm25], groups: [open], both: [bm25, open], list: [bm25] }[version]
const tools = [...finders, ...listed.map((tool) => ({ name: tool.name, description: tool.description ?? '', input_schema: tool.inputSchema, defer_loading: true }))] as unknown as Anthropic.ToolUnion[]
writeFileSync(`${LOGS}/surface.json`, JSON.stringify({ system, finders, deferred: listed.length, groups: groups.length, effort, maxRequests }, null, 1))

// ---- The model, or the script ---------------------------------------------------------------
type Reply = { content: Array<Record<string, any>>; stop_reason: string | null; usage: Record<string, any> }
const results: unknown[] = []
const script = process.env.SCRIPTED ? text.split('\n---\n').map((turn) => JSON.parse(turn) as Array<Record<string, any>>) : []
let scripted = 0
/** A turn is a list of {search, finds}, {open}, {call, input} and {say}, in the blocks the API would send. */
function fromScript(): Reply {
  const turn = script.shift() ?? [{ say: 'Done.' }]
  const content = turn.flatMap((part): Array<Record<string, any>> => {
    const id = `x_${++scripted}`
    if (part.search !== undefined) {
      if (!(finders as readonly { name: string }[]).some((tool) => tool.name === bm25.name)) throw new Error('this version has no tool search')
      return [{ type: 'server_tool_use', id, name: bm25.name, input: { query: part.search } }, { type: 'tool_search_tool_result', tool_use_id: id, content: { type: 'tool_search_tool_search_result', tool_references: part.finds.map((tool_name: string) => ({ type: 'tool_reference', tool_name })) } }]
    }
    if (part.open !== undefined) return [{ type: 'tool_use', id, name: 'open_group', input: { name: part.open } }]
    if (part.call !== undefined) return [{ type: 'tool_use', id, name: part.call, input: fill(part.input ?? {}, results) }]
    return [{ type: 'text', text: part.say }]
  })
  return { content, stop_reason: content.some((block) => block.type === 'tool_use') ? 'tool_use' : 'end_turn', usage: { input_tokens: 0, output_tokens: 0 } }
}
const anthropic = process.env.SCRIPTED ? undefined : new Anthropic({ maxRetries: 6 })
const ask = async (maxTokens: number): Promise<Reply> =>
  anthropic
    ? ((await anthropic.messages.stream({ model, max_tokens: maxTokens, output_config: { effort }, cache_control: { type: 'ephemeral' }, system, tools, messages } as Anthropic.MessageStreamParams).finalMessage()) as unknown as Reply)
    : fromScript()

const messages: Anthropic.MessageParam[] = [{ role: 'user', content: question }]
const row = {
  answer: '', stop: '', requests: 0, resent: 0, finds: [] as string[], loaded: [] as string[], called: [] as string[],
  /** Calls to a tool that nothing had loaded, and calls to a name that is no tool. */
  notLoaded: [] as string[], noTool: [] as string[],
  inputTokens: 0, cacheRead: 0, cacheWrite: 0, outputTokens: 0, ms: 0, error: undefined as string | undefined
}
const save = () => {
  row.ms = Date.now() - started
  writeFileSync(`${LOGS}/row.json`, JSON.stringify(row, null, 1))
  writeFileSync(`${LOGS}/state.json`, JSON.stringify(standin.state(), null, 1))
  writeFileSync(`${LOGS}/history.json`, JSON.stringify(messages, null, 1))
}
let maxTokens = 4000
let failed = false
try {
  while (row.requests < maxRequests) {
    const response = await ask(maxTokens)
    row.requests++
    const { usage } = response
    row.inputTokens += usage.input_tokens + (usage.cache_read_input_tokens ?? 0) + (usage.cache_creation_input_tokens ?? 0)
    row.cacheRead += usage.cache_read_input_tokens ?? 0
    row.cacheWrite += usage.cache_creation_input_tokens ?? 0
    row.outputTokens += usage.output_tokens
    row.stop = response.stop_reason ?? ''
    // A reply cut off at the limit is dropped and the request sent again, once, with four times the limit.
    if (response.stop_reason === 'max_tokens' && maxTokens < 16000) {
      maxTokens *= 4
      row.resent++
      continue
    }
    const back: Anthropic.ContentBlockParam[] = []
    const notes: string[] = []
    for (const block of response.content) {
      if (block.type === 'server_tool_use') row.finds.push(String(block.input?.query ?? JSON.stringify(block.input)))
      else if (block.type === 'tool_search_tool_result') row.loaded.push(...(block.content?.tool_references ?? []).map((ref: { tool_name: string }) => ref.tool_name))
      else if (block.type === 'text') row.answer += `${block.text}\n`
      else if (block.type === 'tool_use' && block.name === 'open_group' && (finders as readonly unknown[]).includes(open)) {
        const name = String(block.input?.name ?? '').trim()
        const group = members.get(name)
        row.finds.push(name)
        if (!group?.tools.length) back.push({ type: 'tool_result', tool_use_id: block.id, content: `No group named ${name}.`, is_error: true })
        else {
          row.loaded.push(...group.tools)
          back.push({ type: 'tool_result', tool_use_id: block.id, content: group.tools.map((tool) => ({ type: 'tool_reference', tool_name: tool })) } as unknown as Anthropic.ContentBlockParam)
          if (group.instructions) notes.push(`Instructions of group ${name}:\n${group.instructions}`)
        }
      } else if (block.type === 'tool_use') {
        if (!names.has(block.name)) {
          row.noTool.push(block.name)
          back.push({ type: 'tool_result', tool_use_id: block.id, content: `No tool named ${block.name}.`, is_error: true })
          continue
        }
        row.called.push(block.name)
        if (!row.loaded.includes(block.name)) row.notLoaded.push(block.name)
        const result = (await caller.callTool({ name: block.name, arguments: block.input ?? {} })) as { content: { type: 'text'; text: string }[]; isError?: boolean }
        results.push(JSON.parse(result.content[0]!.text).result)
        back.push({ type: 'tool_result', tool_use_id: block.id, content: result.content, ...(result.isError && { is_error: true }) })
      }
    }
    messages.push({ role: 'assistant', content: response.content as unknown as Anthropic.ContentBlockParam[] })
    if (response.stop_reason !== 'pause_turn' && response.stop_reason !== 'tool_use') break
    if (back.length) messages.push({ role: 'user', content: [...back, ...notes.map((note) => ({ type: 'text' as const, text: note }))] })
    save()
  }
} catch (error) {
  failed = true
  row.error = error instanceof Anthropic.APIError ? `${error.status} ${error.message}` : String(error)
  console.error(error)
}
save()
await flat.close()
await grouped.close()
server.closeAllConnections()
server.close()
// A trial the provider or the program broke ends as an error, so it is not counted as the model's.
process.exit(failed ? 1 : 0)
