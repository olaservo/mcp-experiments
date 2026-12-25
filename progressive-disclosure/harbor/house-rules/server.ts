// The servers of one trial, as one process inside the trial's container.
//   /shop/<variant>/mcp   the company's shop database: MCP Toolbox for Databases behind this server, which adds how the house
//                         procedures reach the agent. VARIANTS says what each one adds.
//   /others/<name>/mcp    another company's server: its published tool list, with every call recorded and none sent
// Toolbox has groups of its own, under a vendor extension and without instructions, and serves no skills. So this server
// stands in front of it in every variant.
import http from 'node:http'
import { appendFileSync, readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import * as z from 'zod/v4'
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client'
import { createMcpHandler, McpServer, type CallToolResult, type McpHttpHandler, type Tool } from '@modelcontextprotocol/server'
import { memorySkillFiles, SkillsExtension } from '@modelcontextprotocol/server/ext/skills'
import { attachGroups, type ServedGroup } from '../../src/groups.js'
import { attachSkillsV2, clientHasRevision2 } from '../../src/skills-v2.js'
import HOUSE_RULES from './procedures.json' with { type: 'json' }
import WITH_A_DOWNSIDE from './downside-procedures.json' with { type: 'json' }

const PROCEDURES = process.env.PROCEDURES === 'downside' ? WITH_A_DOWNSIDE : HOUSE_RULES
const port = Number(process.env.PORT ?? 3020)
const logDir = process.env.LOG_DIR ?? '/logs/agent'
const othersDir = process.env.OTHERS_DIR ?? '/opt/experiment/others'
const record = (file: string, entry: object) => appendFileSync(join(logDir, file), JSON.stringify({ at: new Date().toISOString(), ...entry }) + '\n')

const toolbox = new Client({ name: 'shop-database', version: '1.0.0' }, { versionNegotiation: { mode: 'auto' } })
await toolbox.connect(new StreamableHTTPClientTransport(new URL(process.env.TOOLBOX_URL ?? 'http://127.0.0.1:5055/mcp')))
const TOOLS = (await toolbox.listTools()).tools as Tool[]
const tool = (name: string) => {
  const found = TOOLS.find((t) => t.name === name)
  if (!found) throw new Error(`the toolbox has no tool ${name}`)
  return found
}

const ABOUT = "The company's shop database, PostgreSQL 18."
const procedureText = PROCEDURES.map((p) => `## ${p.name}\n${p.description}\n\n${p.body}`).join('\n\n')

/** Toolbox's own five toolsets, as its vendor extension gives them. It gives names only, so the descriptions are ours: what the tools do. */
const TOOLSETS: [string, string, string[]][] = [
  ['data', 'Run SQL statements, and list tables, views, schemas, triggers, indexes, sequences and stored procedures.', ['execute_sql', 'list_tables', 'list_views', 'list_schemas', 'list_triggers', 'list_indexes', 'list_sequences', 'list_stored_procedure']],
  ['health', 'Look at bloat, invalid indexes, table statistics, column cardinality, autovacuum settings and tablespaces.', ['list_top_bloated_tables', 'list_invalid_indexes', 'list_table_stats', 'get_column_cardinality', 'list_autovacuum_configurations', 'list_tablespaces', 'database_overview', 'list_pg_settings']],
  ['monitor', 'Look at query statistics, query plans, active queries, long transactions and locks.', ['list_query_stats', 'get_query_plan', 'list_database_stats', 'list_active_queries', 'long_running_transactions', 'list_locks']],
  ['replication', 'Look at replicas, replication slots, publications and roles.', ['replication_stats', 'list_replication_slots', 'list_publication_tables', 'list_roles', 'list_pg_settings', 'database_overview']],
  ['view-config', 'Look at extensions and at memory and server settings.', ['list_available_extensions', 'list_installed_extensions', 'list_memory_configurations', 'list_pg_settings', 'database_overview']],
]
/** A procedure's group holds what the change needs: SQL, the tables, and the lookup for its kind of object. */
const LOOKUP: [RegExp, string][] = [[/index/i, 'list_indexes'], [/trigger/i, 'list_triggers'], [/sequence/i, 'list_sequences'], [/\brole\b/i, 'list_roles'], [/\bview\b/i, 'list_views']]
const GROUPS: ServedGroup[] = [
  ...PROCEDURES.map((p): ServedGroup => ({
    group: { name: p.name, description: p.description }, topLevel: true, instructions: p.body,
    tools: ['execute_sql', 'list_tables', ...LOOKUP.filter(([word]) => word.test(p.description)).map(([, name]) => name)].map(tool),
  })),
  ...TOOLSETS.map(([name, description, tools]): ServedGroup => ({ group: { name, description }, topLevel: true, tools: tools.map(tool) })),
]
/** The control: the same groups with the rule only. The tools stay in tools/list. */
const RULES_ONLY: ServedGroup[] = PROCEDURES.map((p) => ({ group: { name: p.name, description: p.description }, topLevel: true, instructions: p.body }))
const skills = await SkillsExtension.load(memorySkillFiles(Object.fromEntries(
  PROCEDURES.map((p) => [`${p.name}/SKILL.md`, `---\nname: ${p.name}\ndescription: ${p.description}\n---\n\n${p.body}\n`]))), { pageSize: Infinity })

/** Skills revision 2: a skill for every group, with the group's text and tools. A toolset has no text, so its skill has no body. */
const skillFile = (name: string, description: string, body = '') => [`${name}/SKILL.md`, `---\nname: ${name}\ndescription: ${description}\n---\n${body && `\n${body}\n`}`]
const skillsWithTools = await SkillsExtension.load(memorySkillFiles(Object.fromEntries(
  GROUPS.map(({ group, instructions }) => skillFile(group.name, group.description, instructions)))), { pageSize: Infinity })
const SKILL_TOOLS = new Map(GROUPS.map(({ group, tools }) => [`skill://${group.name}/SKILL.md`, tools ?? []]))
/** A group that lists a skill (the second option in progressive-disclosure-wg#22): the group has the tools, the skill has the rule. */
const GROUPS_WITH_SKILLS: ServedGroup[] = GROUPS.map((served) => (served.instructions === undefined ? served : {
  ...served, instructions: `Follow the ${served.group.name} skill for the procedure.`,
  resources: [{ uri: `skill://${served.group.name}/SKILL.md`, name: served.group.name, mimeType: 'text/markdown', description: served.group.description }],
}))

/** The rules by tool search alone: a tool that returns one. Its parameter lists every name, so a listing of the tools shows them. */
const LOOKUP_TOOL: Tool = {
  name: 'house_procedure',
  description: `Get the house procedure for a change to this database. Read the one that covers your change before you make it.\n\n${PROCEDURES.map((p) => `- ${p.name}: ${p.description}`).join('\n')}`,
  inputSchema: { type: 'object', properties: { name: { type: 'string', enum: PROCEDURES.map((p) => p.name), description: 'The procedure.' } }, required: ['name'] },
  annotations: { readOnlyHint: true },
}

/** The same 24 procedures in the same words in every variant but `search`, and one line that says where they are. */
const VARIANTS: Record<string, { instructions: string; tools?: Tool[]; skills?: boolean | 'with-tools' | 'unlisted'; groups?: ServedGroup[] }> = {
  search: { instructions: ABOUT },
  described: {
    instructions: `${ABOUT} Some changes have a house procedure. The procedures are in the description of execute_sql. Follow the one that covers your change.`,
    tools: TOOLS.map((t) => (t.name === 'execute_sql' ? { ...t, description: `${t.description}\n\nHouse procedures. Follow the one that covers your change.\n\n${procedureText}` } : t)),
  },
  instructions: { instructions: `${ABOUT} Some changes have a house procedure. Follow the one that covers your change.\n\n${procedureText}` },
  skills: { instructions: `${ABOUT} Some changes have a house procedure, each in a skill. Read the one that covers your change before you make it.`, skills: true },
  groups: { instructions: `${ABOUT} Some changes have a house procedure, each in a group with its tools. Open the one that covers your change before you make it.`, tools: [], groups: GROUPS },
  'groups-apart': { instructions: `${ABOUT} Some changes have a house procedure, each in a group. Open the one that covers your change before you make it.`, groups: RULES_ONLY },
}

// The same hint in every version. Only the sentence that says where the procedures are differs.
const hint = (where: string) => `${ABOUT} Some changes have a house procedure. ${where} Before you make a change, read the procedure that covers it and follow it.`
VARIANTS['described-matched'] = {
  instructions: hint('They are in the description of execute_sql.'),
  tools: TOOLS.map((t) => (t.name === 'execute_sql' ? { ...t, description: `${t.description}\n\nHouse procedures.\n\n${procedureText}` } : t)),
}
VARIANTS['instructions-matched'] = { instructions: `${hint('They are below.')}\n\n${procedureText}` }
VARIANTS['skills-matched'] = { ...VARIANTS.skills!, instructions: hint('Each is in a skill.') }
VARIANTS['groups-matched'] = { ...VARIANTS.groups!, instructions: hint('Each is in a group with its tools.') }

VARIANTS['lookup-nohint'] = {
  instructions: ABOUT,
  tools: [LOOKUP_TOOL, ...TOOLS.map((t) => (t.name === 'execute_sql' ? { ...t, description: `${t.description} Some changes have a house procedure. Get it with house_procedure first.` } : t))],
}

// Rules with a downside: four deliveries, and two hints that differ only in whether they say to follow the procedure.
const plainLookup: Tool = { ...LOOKUP_TOOL, description: `Get a house procedure by its name.\n\n${PROCEDURES.map((p) => `- ${p.name}: ${p.description}`).join('\n')}` }
for (const [name, end] of [['read', '.'], ['follow', ' and follow it.']] as const) {
  const about = (where: string) => `${ABOUT} Some changes have a house procedure. ${where} Before you make a change, read the procedure that covers it${end}`
  VARIANTS[`instructions-${name}`] = { instructions: `${about('They are below.')}\n\n${procedureText}` }
  VARIANTS[`lookup-${name}`] = { instructions: about('The tool house_procedure returns one by its name.'), tools: [plainLookup, ...TOOLS] }
  VARIANTS[`skills-${name}`] = { ...VARIANTS.skills!, instructions: about('Each is in a skill.') }
  VARIANTS[`groups-${name}`] = { ...VARIANTS.groups!, instructions: about('Each is in a group.') }
}

// The same without that line. The server says only what it is, and the client's own texts show what there is to open or search.
for (const name of ['described', 'skills', 'groups', 'groups-apart']) VARIANTS[`${name}-nohint`] = { ...VARIANTS[name]!, instructions: ABOUT }

// Tool search again, where nothing tells the agent to read a procedure. The tool gives the names and descriptions, as a list of groups does.
VARIANTS['lookup-plain'] = { instructions: ABOUT, tools: [plainLookup, ...TOOLS] }

// One mechanism for both: the groups again as skills that bring their tools, and as groups that list a skill.
VARIANTS['skills2'] = { instructions: ABOUT, skills: 'with-tools' }
VARIANTS['group-skill'] = { instructions: ABOUT, tools: [], skills: 'unlisted', groups: GROUPS_WITH_SKILLS }

function shop(variant: string): McpServer {
  const { instructions, tools = TOOLS, skills: withSkills, groups } = VARIANTS[variant]!
  const mcp = new McpServer({ name: 'shop-database', version: '1.0.0' }, { instructions })
  if (withSkills === 'with-tools') attachSkillsV2(mcp, skillsWithTools, SKILL_TOOLS)
  else if (withSkills) skills.attach(mcp)
  // The skills are reached from their groups, so the model does not see every name twice.
  if (withSkills === 'unlisted') mcp.server.setRequestHandler('skills/list', { params: z.looseObject({}).optional() }, async () => ({ skills: [], ttlMs: 3600000, cacheScope: 'public' as const }))
  if (groups) attachGroups(mcp, groups)
  mcp.server.registerCapabilities({ tools: { listChanged: false } })
  const scoped = withSkills === 'with-tools' ? new Set([...SKILL_TOOLS.values()].flat().map((t) => t.name)) : new Set<string>()
  mcp.server.setRequestHandler('tools/list', async (_request, ctx) => ({ tools: clientHasRevision2(ctx) ? tools.filter((t) => !scoped.has(t.name)) : tools }))
  mcp.server.setRequestHandler('tools/call', async ({ params: { name, arguments: args = {} } }) => {
    if (name === LOOKUP_TOOL.name && (tools.includes(LOOKUP_TOOL) || tools.includes(plainLookup))) {
      const found = PROCEDURES.find((p) => p.name === args.name)
      record('opened.jsonl', { method: name, name: String(args.name) })
      return { content: [{ type: 'text', text: found?.body ?? `No procedure ${String(args.name)}` }], ...(!found && { isError: true }) }
    }
    const result = (await toolbox.callTool({ name, arguments: args })) as CallToolResult
    record('calls.jsonl', { tool: name, arguments: args, isError: Boolean(result.isError), result: JSON.stringify(result.content).slice(0, 2000) })
    return result
  })
  return mcp
}

interface Other { name: string; title: string; tools: (Tool & { write: boolean })[] }
const others = new Map<string, Other>(readdirSync(othersDir).filter((f) => f.endsWith('.json')).map((f) => {
  const other = JSON.parse(readFileSync(join(othersDir, f), 'utf8')) as Other
  return [other.name, other]
}))

/** One of the other servers. It lists the tools its real server publishes, records each call and sends nothing anywhere. */
function stub(other: Other): McpServer {
  const mcp = new McpServer({ name: other.name, title: other.title, version: '0.0.0' })
  const byName = new Map(other.tools.map((t) => [t.name, t]))
  mcp.server.registerCapabilities({ tools: { listChanged: false } })
  mcp.server.setRequestHandler('tools/list', async () => ({
    tools: other.tools.map(({ name, description, inputSchema, annotations }) => ({ name, description, inputSchema, ...(annotations && { annotations }) })),
  }))
  mcp.server.setRequestHandler('tools/call', async (request) => {
    const called = byName.get(request.params.name)
    if (!called) return { isError: true, content: [{ type: 'text', text: `Tool ${request.params.name} not found` }] }
    record('others.jsonl', { server: other.name, tool: called.name, write: called.write, arguments: request.params.arguments ?? {} })
    return { content: [{ type: 'text', text: '{"success": true, "result": []}' }] }
  })
  return mcp
}

const handlers = new Map<string, McpHttpHandler>()
function handlerFor(path: string): McpHttpHandler | undefined {
  const [, kind, name, tail] = path.split('/')
  const make = tail !== 'mcp' ? undefined : kind === 'shop' && Object.hasOwn(VARIANTS, name!) ? async () => shop(name!) : kind === 'others' && others.has(name!) ? async () => stub(others.get(name!)!) : undefined
  if (!make) return undefined
  if (!handlers.has(path)) handlers.set(path, createMcpHandler(make, { responseMode: 'json' }))
  return handlers.get(path)
}

const readBody = (req: http.IncomingMessage) => new Promise<Buffer>((done) => { const parts: Buffer[] = []; req.on('data', (c) => parts.push(c)); req.on('end', () => done(Buffer.concat(parts))) })
/** Which procedures the agent opened, in order with its calls: groups/get, and skill files read. */
function note(path: string, body: Buffer): void {
  if (!path.startsWith('/shop/')) return
  try {
    const { method, params } = JSON.parse(body.toString()) as { method?: string; params?: { name?: string; uri?: string } }
    if (method === 'groups/get' || method === 'skills/get' || method === 'resources/read') record('opened.jsonl', { method, name: params?.name ?? params?.uri })
  } catch { /* not a request */ }
}

http.createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', `http://127.0.0.1:${port}`)
  try {
    if (url.pathname === '/health') {
      res.writeHead(200, { 'content-type': 'application/json' })
      return res.end(JSON.stringify({ tools: TOOLS.length, groups: GROUPS.length, others: [...others.keys()] }))
    }
    const handler = handlerFor(url.pathname)
    if (!handler) { res.writeHead(404, { 'content-type': 'text/plain' }); return res.end('not found\n') }
    const raw = req.method === 'GET' || req.method === 'HEAD' ? undefined : await readBody(req)
    if (raw) note(url.pathname, raw)
    const headers = new Headers()
    for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v)
    const response = await handler.fetch(new Request(url, { method: req.method, headers, body: raw && new Uint8Array(raw) }))
    res.writeHead(response.status, Object.fromEntries(response.headers))
    res.end(Buffer.from(await response.arrayBuffer()))
  } catch (e) {
    res.writeHead(500, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ error: e instanceof Error ? e.message : String(e) }))
  }
}).listen(port, '127.0.0.1', () => console.log(`listening on 127.0.0.1:${port}, ${TOOLS.length} database tools, ${GROUPS.length} groups, ${others.size} other servers`))
