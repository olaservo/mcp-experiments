// Builds the repo and offline room indexes from every <project>/docs/experiments/*.md and <project>/docs/surveys/*.md.
// node scripts/build-index.mjs writes them. --check exits 1 if an output is out of date.
// --site also stages the hosted room for Cloudflare, after the index check or write.
import { readFileSync, writeFileSync, readdirSync, existsSync, statSync } from 'node:fs'
import { join, dirname, normalize, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import search from '../room/search.js'

const REPO = 'olaservo/mcp-experiments'
const REF = 'main'
// Versions of docs/card-format.md this script can read.
const CARD_FORMATS = [1]
// Versions of docs/survey-format.md this script can read.
const SURVEY_FORMATS = [1]
// Versions of docs/idea-format.md this script can read.
const IDEA_FORMATS = [1]
const IDEA_STATUSES = ['not-reviewed', 'reviewed', 'planned', 'set-aside']
const IDEA_ROWS = ['Question', 'Why it matters', 'What we know', 'Expected answer', 'Rough setup', 'Not known yet', 'Where it came from']
const MAX_UNREVIEWED_IDEAS = 20
const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const raw = (p) => `https://raw.githubusercontent.com/${REPO}/${REF}/${p}`
const posix = (p) => p.split('\\').join('/')

const projects = readdirSync(root)
  .filter((d) => !d.startsWith('.') && statSync(join(root, d)).isDirectory() && ['experiments', 'surveys', 'ideas'].some((kind) => existsSync(join(root, d, 'docs', kind))))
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
  if (!['', 'true', 'false'].includes(value)) throw Error(`${path}: published is "${value}", not true or false. See docs/card-format.md#frontmatter.`)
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

// One row per client under ## Clients, or per server under ## Servers. Each answer is one of the names in the card's Answers row.
function parseSurvey(project, name) {
  const path = `${project}/docs/surveys/${name}`
  const source = readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n')
  const frontmatter = (source.match(/^---\n[\s\S]*?\n---\n+/) || [''])[0]
  const lines = source.slice(frontmatter.length).split('\n')
  const fail = (message) => { throw Error(`${path}: ${message} See docs/survey-format.md.`) }
  const format = Number((frontmatter.match(/^survey_format: *(\d+) *$/m) || [])[1])
  if (!SURVEY_FORMATS.includes(format)) fail(`survey_format is missing or not one of ${SURVEY_FORMATS.join(', ')}.`)
  const status = (frontmatter.match(/^status: *([\w-]+) *$/m) || [, ''])[1]
  const tagBlock = (frontmatter.match(/^tags:\n((?: +- .*\n)+)/m) || [, ''])[1]
  const tags = [...tagBlock.matchAll(/^ +- *(\S+)/gm)].map((m) => m[1]).filter((t) => t !== 'survey-card')
  const heading = (lines[0] || '').replace(/^#\s+/, '')
  const dated = heading.match(/,? (\d{4}-\d{2}-\d{2})$/)
  const card = section(lines, '## Card')
  const rows = {}
  for (const l of card) {
    const r = l.match(/^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$/)
    if (r && r[1] && !/^:?-+:?$/.test(r[1])) rows[r[1]] = r[2]
  }
  const topic = (rows.Topic || '').toLowerCase().replace(/\s+/g, '-')
  if (tags.filter((t) => t.startsWith('topic/')).join(', ') !== 'topic/' + topic) fail(`the topic tag does not match the Topic row "${topic}".`)
  if (!tags.some((t) => t.startsWith('method/'))) fail('no method/ tag.')
  const property = (frontmatter.match(/^question: *(.*)$/m) || [, ''])[1].trim()
  const question = property.startsWith('"') ? JSON.parse(property) : property.startsWith("'") ? property.slice(1, -1).replace(/''/g, "'") : property
  const asked = (rows.Question || '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/`/g, '')
  if (question !== asked) fail(`the question property does not match the Question row.\n  property: ${question}\n  row:      ${asked}\n`)
  // Each answer is a name in backticks, then a colon and what it means.
  const answers = [...(rows.Answers || '').matchAll(/`([^`]+)`:\s*([^`]*)/g)].map((m) => ({ name: m[1], meaning: m[2].trim() }))
  if (!answers.length) fail('the Answers row names no answers.')
  const unit = lines.some((l) => l.trim() === '## Servers') ? 'server' : 'client'
  const [column, heading2] = unit === 'server' ? ['Server', '## Servers'] : ['Client', '## Clients']
  const table = section(lines, heading2).filter((l) => l.startsWith('|')).map((l) => l.split('|').slice(1, -1).map((c) => c.trim()))
  if ((table[0] || []).join(' | ') !== `${column} | Answer | What it does | Evidence | Read at`) fail(`the ${column}s table does not have the five columns.`)
  const clients = table.slice(2).map((cells) => {
    if (cells.length !== 5) fail(`the row for ${cells[0]} does not have five cells.`)
    const [client, answer, does, evidence, read_at] = cells
    if (!answers.some((a) => a.name === answer)) fail(`${client} has the answer "${answer}", which the Answers row does not name.`)
    return { client, answer, does, evidence, read_at }
  })
  if (!clients.length) fail(`the ${column}s table has no rows.`)
  return {
    kind: 'survey',
    unit,
    project,
    slug: name.replace(/\.md$/, ''),
    path,
    survey_format: format,
    status,
    published: readPublished(frontmatter, path),
    tags,
    title: heading.replace(/,? \d{4}-\d{2}-\d{2}$/, '').trim(),
    date: dated ? dated[1] : name.slice(0, 10),
    threads: search.threadReferences(lines.join('\n')),
    question: rows.Question || '',
    card: rows,
    answers,
    clients,
    findings: bullets(card, 'Findings'),
    limits: bullets(card, 'Main limits'),
  }
}

// An idea nobody has tested. It is kept apart from the experiments and surveys, so no search counts it as evidence.
function parseIdea(project, name) {
  const path = `${project}/docs/ideas/${name}`
  const source = readFileSync(join(root, path), 'utf8').replace(/\r\n/g, '\n')
  const frontmatter = (source.match(/^---\n[\s\S]*?\n---\n+/) || [''])[0]
  const lines = source.slice(frontmatter.length).split('\n')
  const fail = (message) => { throw Error(`${path}: ${message} See docs/idea-format.md.`) }
  const format = Number((frontmatter.match(/^idea_format: *(\d+) *$/m) || [])[1])
  if (!IDEA_FORMATS.includes(format)) fail(`idea_format is missing or not one of ${IDEA_FORMATS.join(', ')}.`)
  const status = (frontmatter.match(/^status: *([\w-]+) *$/m) || [, ''])[1]
  if (!IDEA_STATUSES.includes(status)) fail(`status is not one of ${IDEA_STATUSES.join(', ')}.`)
  const date = (frontmatter.match(/^date: *(\d{4}-\d{2}-\d{2}) *$/m) || [])[1]
  if (!date) fail('date is missing.')
  const tagBlock = (frontmatter.match(/^tags:\n((?: +- .*\n)+)/m) || [, ''])[1]
  const tags = [...tagBlock.matchAll(/^ +- *(\S+)/gm)].map((m) => m[1]).filter((t) => t !== 'idea-card')
  if (tags.filter((t) => t.startsWith('topic/')).length !== 1) fail('it needs one topic/ tag.')
  const rows = {}
  for (const l of lines) {
    const r = l.match(/^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$/)
    if (r && r[1] && !/^:?-+:?$/.test(r[1])) rows[r[1]] = r[2]
  }
  for (const row of IDEA_ROWS) if (!rows[row]) fail(`the ${row} row is missing or empty.`)
  const property = (frontmatter.match(/^question: *(.*)$/m) || [, ''])[1].trim()
  const question = property.startsWith('"') ? JSON.parse(property) : property.startsWith("'") ? property.slice(1, -1).replace(/''/g, "'") : property
  if (question !== rows.Question.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/`/g, '')) fail('the question property does not match the Question row.')
  const closestAt = lines.findIndex((l) => l.startsWith('Closest run: '))
  if (closestAt < 0) fail('the "Closest run:" line is missing.')
  // The line under the title: not reviewed yet, the planned card it became, or why it was set aside.
  const note = lines.slice(1, closestAt).join(' ').replace(/\s+/g, ' ').trim()
  if (status === 'not-reviewed' && !note.startsWith('Not reviewed yet.')) fail('the line under the title does not say "Not reviewed yet."')
  if (status === 'reviewed' && note.startsWith('Not reviewed yet.')) fail('it is reviewed, and the line under the title still says "Not reviewed yet."')
  if ((status === 'planned' || status === 'set-aside') && !note) fail('the line under the title is missing.')
  return {
    project,
    slug: name.replace(/\.md$/, ''),
    path,
    idea_format: format,
    status,
    published: readPublished(frontmatter, path),
    tags,
    title: (lines[0] || '').replace(/^#\s+/, '').trim(),
    date,
    note,
    closest: lines[closestAt].slice('Closest run: '.length).trim(),
    question: rows.Question,
    card: Object.fromEntries(IDEA_ROWS.map((row) => [row, rows[row]])),
  }
}

const files = (p, kind) => existsSync(join(root, p, 'docs', kind)) ? readdirSync(join(root, p, 'docs', kind)).filter((f) => f.endsWith('.md')).sort() : []
const experiments = projects.flatMap((p) => files(p, 'experiments').map((f) => parse(p, f)))
const surveys = projects.flatMap((p) => files(p, 'surveys').map((f) => parseSurvey(p, f)))
const ideas = projects.flatMap((p) => files(p, 'ideas').map((f) => parseIdea(p, f)))
const unreviewed = ideas.filter((idea) => idea.status === 'not-reviewed').length
if (unreviewed > MAX_UNREVIEWED_IDEAS) throw Error(`${unreviewed} ideas are not reviewed, and the limit is ${MAX_UNREVIEWED_IDEAS}. Review one or set one aside. See docs/idea-format.md.`)

const projectInfo = projects.map((p) => {
  const readme = readFileSync(join(root, p, 'README.md'), 'utf8').replace(/\r\n/g, '\n')
  const title = (readme.match(/^#\s+(.*)$/m) || [, p])[1]
  const summary = (readme.split('\n').find((l) => l.trim() && !l.startsWith('#')) || '').trim()
  const index = existsSync(join(root, p, 'docs', 'results.md')) ? `${p}/docs/results.md` : `${p}/README.md`
  const count = surveys.filter((e) => e.project === p).length
  const ideaCount = ideas.filter((e) => e.project === p).length
  return { id: p, title, summary, threads: search.threadReferences(readme), readme: `${p}/README.md`, index, experiments: experiments.filter((e) => e.project === p).length, ...(count ? { surveys: count } : {}), ...(ideaCount ? { ideas: ideaCount } : {}) }
})

// Collect fully qualified references before resolving repo#N in any source.
const sources = [...projectInfo, ...experiments, ...surveys]
const resolveThreads = search.threadResolver(sources.flatMap(source => source.threads))
for (const source of sources) source.threads = resolveThreads(source.threads)

const index = {
  repo: REPO,
  ref: REF,
  about: 'Every experiment card and client survey in this repo. Built by scripts/build-index.mjs from <project>/docs/experiments/*.md and <project>/docs/surveys/*.md. Paths are relative to the repo root. Check commands run from the folder in check.run_from and call no model. A survey has one entry per client or server under clients, with the kind in unit, each with one of the answers listed under answers. The entries under ideas are questions nobody here has tested, most of them not reviewed. They are not evidence.',
  projects: projectInfo,
  experiments,
  surveys,
  ideas,
}
const json = JSON.stringify(index, null, 2) + '\n'

const llms = [
  '# MCP experiments',
  '',
  '> Measurements of Model Context Protocol extensions and drafts, and of the clients, harnesses and gateways that implement them. One folder per project. Each experiment is one Markdown file that opens with a card.',
  '',
  'Each experiment opens with a setup diagram followed by `## Card`: a two-column table (Question, what was compared, on what, models, what was measured, versions, plan, check, raw data), then `Results:` and `Main limits:` bullets. The setup, tables, notes, full limits and the Check command follow under `## Details`. The Check commands recompute the figures from the committed results without calling a model.',
  '',
  'A survey asks one question of a sample of clients or servers. It opens with `## Card` (Question, sample, method, the fixed set of answers), then `Findings:` and `Main limits:` bullets, then `## Clients` or `## Servers`: one row for each with its answer and the source lines it rests on.',
  '',
  'An idea is a question nobody here has tested, and most ideas have not been reviewed. It is not evidence.',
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
    ...(p.index === p.readme ? [] : [`- [Index of experiments](${raw(p.index)})`]),
    ...surveys.filter((e) => e.project === p.id && e.published).slice().reverse()
      .map((e) => `- [Survey: ${e.title}, ${e.date}](${raw(e.path)}): ${e.question.replace(/\s+/g, ' ')}`),
    ...experiments.filter((e) => e.project === p.id && e.published).slice().reverse()
      .map((e) => `- [${e.title}, ${e.date}](${raw(e.path)})${e.status === 'planned' ? ' (planned, not run)' : ''}${e.question ? ': ' + e.question.replace(/\s+/g, ' ') : ''}`),
    ...ideas.filter((e) => e.project === p.id && e.published && e.status !== 'set-aside')
      .map((e) => `- [Untested idea${e.status === 'not-reviewed' ? ', not reviewed' : ''}: ${e.title}](${raw(e.path)}): ${e.question.replace(/\s+/g, ' ')}`),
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
  surveys,
  ideas,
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
  console.log(`Experiment indexes are current: ${experiments.length} experiments, ${surveys.length} surveys and ${ideas.length} ideas in ${projects.length} projects.`)
} else {
  for (const [f, body] of Object.entries(outputs)) writeFileSync(join(root, f), body)
  console.log(`Wrote experiment indexes: ${experiments.length} experiments, ${surveys.length} surveys and ${ideas.length} ideas in ${projects.length} projects.`)
}

if (process.argv.includes('--site')) {
  const { stageRoom } = await import('./site.mjs')
  stageRoom(root, roomCatalog, raw)
}
