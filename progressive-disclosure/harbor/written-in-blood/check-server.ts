// Checks, with no model, that the arms serve the same pages. Usage: npx tsx harbor/written-in-blood/check-server.ts
// Starts build/server.mjs and reads every page of every product through skills, groups and search, and compares each with
// manuals.json. Then prints the size of what each arm lists before anything is opened.
import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as z from 'zod/v4'
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client'
import { SkillsClient } from '@modelcontextprotocol/client/ext/skills'

interface Product { name: string; groups: { name: string }[]; manuals: { name: string; group: string; description: string; pages: { path: string; text: string; sha256: string }[] }[] }
const here = fileURLToPath(new URL('.', import.meta.url))
const GROUPS = 'io.modelcontextprotocol/groups', SKILLS = 'io.modelcontextprotocol/skills'
const Loose = z.looseObject({})
const port = 3921, base = `http://127.0.0.1:${port}`
const data = mkdtempSync(join(tmpdir(), 'blood-server-'))
cpSync(join(here, 'build/manuals.json'), join(data, 'manuals.json'))
cpSync(join(here, 'manuals/groups.json'), join(data, 'groups.json'))
cpSync(join(here, '../open-requests/others'), join(data, 'others'), { recursive: true })
const products = JSON.parse(readFileSync(join(data, 'manuals.json'), 'utf8')) as Product[]
const sha = (text: string) => createHash('sha256').update(text, 'utf8').digest('hex')
const problems: string[] = []
const check = (ok: boolean, message: string) => { if (!ok) problems.push(message) }

async function connect(path: string): Promise<Client> {
  const client = new Client({ name: 'check', version: '0.0.0' }, { capabilities: { extensions: { [GROUPS]: {}, [SKILLS]: {} } }, versionNegotiation: { mode: 'auto' } })
  await client.connect(new StreamableHTTPClientTransport(new URL(`${base}/${path}/mcp`)))
  return client
}
const text = (result: { contents: unknown[] }) => (result.contents[0] as { text: string }).text
/** A page without its frontmatter: the skills arm writes its own on each first page. */
const body = (page: string) => page.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, '')

const server = spawn(process.execPath, [join(here, 'build/server.mjs')], { env: { ...process.env, PORT: String(port), LOG_DIR: data, DATA_DIR: data }, stdio: 'ignore' })
try {
  for (let i = 0; ; i++) { if (await fetch(`${base}/health`).then((r) => r.ok, () => false)) break; if (i > 50) throw new Error('the server did not start'); await new Promise((r) => setTimeout(r, 100)) }
  const groupNames = new Map<string, string>()
  await Promise.all(products.map(async (p) => {
    const want = new Map(p.manuals.flatMap((m) => m.pages.map((x) => [x.path, x] as const)))
    const listed = { skills: 0, groups: 0, search: 0 }
    let foundOf = ''

    await Promise.all([async () => {
    const skills = await connect(`docs/${p.name}/skills`), skillsClient = new SkillsClient(skills)
    const { skills: entries } = await skillsClient.list()
    check(entries.length === p.manuals.length, `${p.name}: ${entries.length} skills for ${p.manuals.length} manuals`)
    let pages = 0
    for (const m of p.manuals) {
      const entry = entries.find((e) => e.frontmatter.name === m.name)
      if (!entry) { problems.push(`${p.name}: no skill ${m.name}`); continue }
      listed.skills += Buffer.byteLength(`${m.name}: ${String(entry.frontmatter.description)}\n`)
      check(entry.frontmatter.description === m.description, `${p.name}/${m.name}: the skill's description differs`)
      const files = entry.resources === 'dynamic' ? [] : entry.resources
      // The client's own rules for a skill. It leaves out a skill that breaks one and says nothing to the model.
      check(/^[a-z0-9]+(-[a-z0-9]+)*$/.test(m.name) && m.name.length <= 64, `${p.name}/${m.name}: not a valid skill name`)
      check(new Set(files.map((f) => f.uri.toLowerCase())).size === files.length, `${p.name}/${m.name}: files that differ only by case`)
      check(files.length === m.pages.length, `${p.name}/${m.name}: ${files.length} files for ${m.pages.length} pages`)
      const wanted = m.pages.map((x, i) => sha(i === 0 ? body(x.text) : x.text))
      for (const f of files) {
        const got = text(await skills.readResource({ uri: f.uri })); pages++
        const at = wanted.indexOf(sha(f.uri.endsWith('/SKILL.md') ? body(got) : got))
        check(at >= 0, `${f.uri}: not a page of ${m.name}`)
        if (at >= 0) wanted.splice(at, 1)
      }
      check(wanted.length === 0, `${p.name}/${m.name}: ${wanted.length} pages missing from the skill`)
    }
    check(pages === want.size, `${p.name}: ${pages} pages through skills, not ${want.size}`)
    await skills.close()
    }, async () => {
    const groups = await connect(`docs/${p.name}/groups`)
    const list = ((await groups.request({ method: 'groups/list', params: {} }, Loose)) as unknown as { groups: { name: string; title?: string; description: string }[] }).groups
    check(list.length === p.groups.length, `${p.name}: ${list.length} groups, not ${p.groups.length}`)
    const seen = new Set<string>()
    for (const g of list) {
      check(!groupNames.has(g.name), `group ${g.name} is in ${groupNames.get(g.name)} and ${p.name}`); groupNames.set(g.name, p.name)
      listed.groups += Buffer.byteLength(`- ${g.name}: ${g.title}. ${g.description}\n`)
      const got = (await groups.request({ method: 'groups/get', params: { name: g.name } }, Loose)) as unknown as { resources: { uri: string; description?: string }[] }
      for (const r of got.resources) {
        const path = r.uri.slice(`docs://${p.name}/`.length)
        check(!seen.has(path), `${p.name}: ${path} is in two groups`); seen.add(path)
        check(Boolean(r.description), `${p.name}: ${path} has no description`)
        check(sha(text(await groups.readResource({ uri: r.uri }))) === want.get(path)?.sha256, `${p.name}: ${path} differs in groups`)
      }
    }
    check(seen.size === want.size, `${p.name}: ${seen.size} pages through groups, not ${want.size}`)
    check((await groups.listResources()).resources.length === 0, `${p.name}: the groups arm lists resources`)
    await groups.close()
    }, async () => {
    const search = await connect(`docs/${p.name}/search`)
    const { tools } = await search.listTools()
    listed.search = Buffer.byteLength(JSON.stringify(tools))
    let found = 0
    for (const m of p.manuals) {
      const result = await search.callTool({ name: 'search_docs', arguments: { query: `${m.name} ${m.description}`, limit: 10 } })
      const paths = (JSON.parse((result.content as { text: string }[])[0]!.text) as { results: { path: string }[] }).results.map((r) => r.path)
      if (m.pages.some((x) => paths.includes(x.path))) found++
      else console.log(`  ${p.name}: a search for the description of ${m.name} does not find it`)
    }
    for (const [path, x] of want) {
      const result = await search.callTool({ name: 'get_page', arguments: { path } })
      check(sha((result.content as { text: string }[])[0]!.text) === x.sha256, `${p.name}: ${path} differs in search`)
    }
    await search.close()
    foundOf = `${found} of ${p.manuals.length}`
    }].map((arm) => arm()))
    console.log(`${p.name.padEnd(11)} ${String(want.size).padStart(4)} pages. Listed bytes: skills ${listed.skills}, groups ${listed.groups}, search ${listed.search}. Found by its own description: ${foundOf}`)
  }))
  let others = 0
  const health = (await fetch(`${base}/health`).then((r) => r.json())) as { others: string[] }
  for (const name of health.others) { const c = await connect(`others/${name}`); others += (await c.listTools()).tools.length; await c.close() }
  const log = existsSync(join(data, 'pages.jsonl')) ? readFileSync(join(data, 'pages.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l) as { server: string; path?: string }) : []
  const total = products.reduce((n, p) => n + p.manuals.reduce((k, m) => k + m.pages.length, 0), 0)
  check(log.length === total * 3 && log.every((l) => l.path), `the log has ${log.length} reads, not ${total * 3}`)
  console.log(`${others} tools on the other servers. ${total} pages read three times, ${log.length} in the log. ${problems.length} problems`)
  for (const p of problems.slice(0, 40)) console.log('  ' + p)
} finally {
  server.kill()
  await new Promise((r) => setTimeout(r, 300))
  rmSync(data, { recursive: true, force: true })
}
process.exit(problems.length ? 1 : 0)
