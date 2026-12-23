// Builds the repo and offline room indexes from every <project>/docs/experiments/*.md.
// node scripts/build-index.mjs writes them. --check exits 1 if an output is out of date.
import { readFileSync, writeFileSync, readdirSync, existsSync, statSync } from 'node:fs'
import { join, dirname, normalize, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import search from '../room/search.js'

const REPO = 'olaservo/mcp-experiments'
const REF = 'main'
// Versions of docs/card-format.md this script can read.
const CARD_FORMATS = [1]
const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const raw = (p) => `https://raw.githubusercontent.com/${REPO}/${REF}/${p}`
const posix = (p) => p.split('\\').join('/')

const projects = readdirSync(root)
  .filter((d) => !d.startsWith('.') && statSync(join(root, d)).isDirectory() && existsSync(join(root, d, 'docs', 'experiments')))
  .sort()

// Lines of one section: from its heading to the next heading of the same or a higher level.
function section(lines, heading) {
  const level = heading.match(/^#+/)[0].length
  const start = lines.findIndex((l) => l.trim() === heading)
  if (start < 0) return []
  const out = []
  for (const l of lines.slice(start + 1)) {
    const m = l.match(/^(#+)\s/)
    if (m && m[1].length <= level) break
    out.push(l)
  }
  return out
}

function bullets(lines, label) {
  const start = lines.findIndex((l) => l.trim().startsWith(label) && l.trim().endsWith(':'))
  if (start < 0) return []
  const out = []
  for (const l of lines.slice(start + 1)) {
    if (l.startsWith('- ')) out.push(l.slice(2).trim())
    else if (l.trim() && !l.startsWith('  ')) break
  }
  return out
}

// Links in a row, with relative paths resolved to repo paths.
function links(text, fileDir) {
  return [...text.matchAll(/\[(?:[^\[\]`]|`[^`]*`)+\]\(([^)\s]+)\)/g)].map((m) => {
    const href = m[1]
    if (/^[a-z]+:/i.test(href)) return href
    const [p] = href.split('#')
    return posix(normalize(join(fileDir, p))).replace(/\/$/, '') + (p.endsWith('/') ? '/' : '')
  })
}

// The source diagrams are GitHub Mermaid flowcharts. Each branch connects the setup
// to a measurement. Reusing the measurement ID draws one shared endpoint.
function readDiagram(lines, path) {
  const diagram = section(lines, '## What was tested').map(line => line.trim()).filter(Boolean)
  if (!diagram.length) return
  const [fence, direction, first, ...branches] = diagram
  const setup = /^setup\["([^"<>]+)"\]$/.exec(first)
  const invalid = () => { throw Error('Invalid setup diagram in ' + path) }
  if (fence !== '```mermaid' || direction !== 'flowchart TD' || !setup || branches.pop() !== '```' || !branches.length) invalid()
  // Optional lines after the branches mark the baseline arm: class <id> baseline
  const baselines = new Set()
  while (branches.length && /^class \w+ baseline$/.test(branches.at(-1))) baselines.add(branches.pop().split(' ')[1])
  const outcomes = new Map()
  const names = new Set(['setup'])
  const paths = branches.map(line => {
    const match = /^setup --> (\w+)\["([^"<>]+)"\] --> (\w+)(?:\["([^"<>]+)"\])?$/.exec(line)
    if (!match) invalid()
    const [, arm, condition, id, label] = match
    if (names.has(arm) || outcomes.has(arm) || arm === id) invalid()
    names.add(arm)
    if (names.has(id) || (label ? outcomes.has(id) : !outcomes.has(id))) invalid()
    if (label) outcomes.set(id, label)
    return { id: arm, condition, measure: outcomes.get(id), ...(baselines.has(arm) ? { baseline: true } : {}) }
  })
  for (const id of baselines) if (!paths.some(path => path.id === id)) invalid()
  return { setup: setup[1], paths }
}

// Only published: true puts a card on the hosted room. A missing or empty property counts as false.
function readPublished(frontmatter, path) {
  const value = (frontmatter.match(/^published:[ \t]*(.*?)[ \t]*$/m) || [, ''])[1]
  if (!['', 'true', 'false'].includes(value)) throw Error(`${path}: published is "${value}", not true or false. See docs/card-format.md.`)
  return value === 'true'
}

function parse(project, name) {
  const path = `${project}/docs/experiments/${name}`
  const source = readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n')
  // Obsidian properties. The indexes are built from the card below them.
  const frontmatter = (source.match(/^---\n[\s\S]*?\n---\n+/) || [''])[0]
  const text = source.slice(frontmatter.length)
  const format = Number((frontmatter.match(/^card_format: *(\d+) *$/m) || [])[1])
  if (!CARD_FORMATS.includes(format)) throw Error(`${path}: card_format is missing or not one of ${CARD_FORMATS.join(', ')}. See docs/card-format.md.`)
  const status = (frontmatter.match(/^status: *([\w-]+) *$/m) || [, ''])[1]
  const published = readPublished(frontmatter, path)
  // The room filters by these. experiment-card is on every card, so it is left out.
  const tagBlock = (frontmatter.match(/^tags:\n((?: +- .*\n)+)/m) || [, ''])[1]
  const tags = [...tagBlock.matchAll(/^ +- *(\S+)/gm)].map((m) => m[1]).filter((t) => t !== 'experiment-card')
  const lines = text.split('\n')
  const heading = (lines[0] || '').replace(/^#\s+/, '')
  const dates = heading.match(/(\d{4}-\d{2}-\d{2})(?: to (\d{4}-\d{2}-\d{2}))?/)
  const title = heading.replace(/,? \d{4}-\d{2}-\d{2}(?: to \d{4}-\d{2}-\d{2})?/, '').trim()
  const card = section(lines, '## Card')
  const rows = {}
  for (const l of card) {
    const r = l.match(/^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$/)
    if (r && r[1] && !/^:?-+:?$/.test(r[1])) rows[r[1]] = r[2]
  }
  const topicTags = [...frontmatter.matchAll(/\btopic\/([\w-]+)/g)].map((m) => m[1]).join(', ')
  const topic = (rows.Topic || '').toLowerCase().replace(/\s+/g, '-')
  if (topicTags !== topic) throw Error(`${path}: topic tag "${topicTags}" does not match the Topic row "${topic}"`)
  // The question property is the Question row without links or code marks.
  const property = (frontmatter.match(/^question: *(.*)$/m) || [, ''])[1].trim()
  const question = property.startsWith('"') ? JSON.parse(property) : property.startsWith("'") ? property.slice(1, -1).replace(/''/g, "'") : property
  const asked = (rows.Question || '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/`/g, '')
  if (question !== asked) throw Error(`${path}: question property does not match the Question row.\n  property: ${question}\n  row:      ${asked}`)
  const fileDir = dirname(path)
  const check = (lines.some((l) => l.trim() === '## Check') ? section(lines, '## Check') : section(lines, '### Check')).join('\n')
  // Commands in code blocks, else inline code that starts with a command.
  let commands = [...check.matchAll(/```(?:bash|sh)?\n([\s\S]*?)```/g)].flatMap((b) => b[1].split('\n').filter((c) => c.trim()))
  if (!commands.length) commands = [...check.matchAll(/`((?:npx|npm|node|python|uv|bash|cd) [^`]+)`/g)].map((c) => c[1])
  return {
    project,
    slug: name.replace(/\.md$/, ''),
    path,
    card_format: format,
    status,
    published,
    tags,
    title,
    date: dates ? dates[1] : name.slice(0, 10),
    ...(dates && dates[2] ? { date_end: dates[2] } : {}),
    threads: search.threadReferences(text),
    question: rows.Question || '',
    diagram: readDiagram(lines, path),
    card: rows,
    results: bullets(card, 'Results'),
    limits: bullets(card, 'Main limits'),
    raw_data: links(rows['Raw data'] || '', fileDir),
    check: { run_from: project, commands },
  }
}

const experiments = projects.flatMap((p) =>
  readdirSync(join(root, p, 'docs', 'experiments')).filter((f) => f.endsWith('.md')).sort().map((f) => parse(p, f)))

const projectInfo = projects.map((p) => {
  const readme = readFileSync(join(root, p, 'README.md'), 'utf8').replace(/\r\n/g, '\n')
  const title = (readme.match(/^#\s+(.*)$/m) || [, p])[1]
  const summary = (readme.split('\n').find((l) => l.trim() && !l.startsWith('#')) || '').trim()
  return { id: p, title, summary, threads: search.threadReferences(readme), readme: `${p}/README.md`, index: `${p}/docs/results.md`, experiments: experiments.filter((e) => e.project === p).length }
})

// Collect fully qualified references before resolving repo#N in any source.
const sources = [...projectInfo, ...experiments]
const resolveThreads = search.threadResolver(sources.flatMap(source => source.threads))
for (const source of sources) source.threads = resolveThreads(source.threads)

const index = {
  repo: REPO,
  ref: REF,
  about: 'Every experiment card in this repo. Built by scripts/build-index.mjs from <project>/docs/experiments/*.md. Paths are relative to the repo root. Check commands run from the folder in check.run_from and call no model.',
  projects: projectInfo,
  experiments,
}
const json = JSON.stringify(index, null, 2) + '\n'

const llms = [
  '# MCP experiments',
  '',
  '> Measurements of Model Context Protocol extensions and drafts, and of the clients, harnesses and gateways that implement them. One folder per project. Each experiment is one Markdown file that opens with a card.',
  '',
  'Each experiment opens with a setup diagram followed by `## Card`: a two-column table (Question, what was compared, on what, models, what was measured, versions, plan, check, raw data), then `Results:` and `Main limits:` bullets. The setup, tables, notes, full limits and the Check command follow under `## Details`. The Check commands recompute the figures from the committed results without calling a model.',
  '',
  `- [cards.json](${raw('cards.json')}): every card's rows, results, limits, raw data paths and Check commands, as one JSON file`,
  `- [README](${raw('README.md')}): open the illustrated room locally, search by a decision or PR, or draft a hypothesis issue with the agent CLI`,
  '',
  ...projectInfo.flatMap((p) => [
    `## ${p.title}`,
    '',
    p.summary,
    '',
    `- [README](${raw(p.readme)})`,
    `- [Index of experiments](${raw(p.index)})`,
    ...experiments.filter((e) => e.project === p.id && e.published).slice().reverse()
      .map((e) => `- [${e.title}, ${e.date}](${raw(e.path)})${e.status === 'planned' ? ' (planned, not run)' : ''}${e.question ? ': ' + e.question.replace(/\s+/g, ' ') : ''}`),
    '',
  ]),
].join('\n')

// A classic script also works when the room is opened directly from a local checkout.
const roomCatalog = {
  repo: REPO,
  ref: REF,
  projects: projectInfo.map(({ id, title, threads }) => ({ id, title, threads })),
  experiments: experiments.map(({ project, slug, path, status, published, tags, title, date, date_end, threads, question, diagram, card, results, limits }) =>
    ({ project, slug, path, status, published, tags, title, date, date_end, threads, question, diagram, card, results, limits })),
}
const roomScript = '// Generated by scripts/build-index.mjs from the experiment cards.\n' +
  'const roomCatalog = ' + JSON.stringify(roomCatalog, null, 2) + ';\n'
const outputs = { 'cards.json': json, 'llms.txt': llms, 'room/catalog.js': roomScript }
if (process.argv.includes('--check')) {
  const stale = Object.entries(outputs).filter(([f, body]) => !existsSync(join(root, f)) || readFileSync(join(root, f), 'utf8').replace(/\r\n/g, '\n') !== body)
  if (stale.length) {
    console.error(`Out of date: ${stale.map(([f]) => f).join(', ')}. Run node scripts/build-index.mjs and commit.`)
    process.exit(1)
  }
  console.log(`Experiment indexes are current: ${experiments.length} experiments in ${projects.length} projects.`)
} else {
  for (const [f, body] of Object.entries(outputs)) writeFileSync(join(root, f), body)
  console.log(`Wrote experiment indexes: ${experiments.length} experiments in ${projects.length} projects.`)
}
