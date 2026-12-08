// Runs the bookshelf tasks (tasks/bookshelf-tasks.json) on the Messages API. The book sections are MCP resources read
// from a local personal-bookshelf server, and the model reaches them in one of three arms:
//   flat    every section's URI, title and description is in the system prompt.
//   groups  the chapters are in the system prompt as groups. A client tool `open_group` lists a chapter's sections.
//   search  only the book titles are in the system prompt. A client tool `search_sections` runs BM25 over section titles
//           and descriptions and returns five unless the model passes `limit` (at most 20).
//   fulltext  as search, with BM25 over section titles and text.
//   closed  no tools and no listing: the model answers from what it knows.
//   given   no tools: the task's key sections are in the user message.
// In the flat, groups, search and fulltext arms `read_resource` returns a section's text. With --books all the other three books on the shelf are in the
// catalog too. A trial runs until the model stops or --max-requests is reached.
// Scored per trial: whether a section in the answer key or its alternates was read, whether the first read was one, and
// the sections the answer names. `--judge` grades each answer against tasks/bookshelf-references.json with Sonnet 5.5.
// Answers are written to a .local.jsonl file next to the trials, kept out of git, since some quote the book at length.
// Every paid request is added to results/bookshelf/spend.jsonl, and the run stops when the total reaches --cap.
// Usage: tsx scripts/bookshelf-run.ts --arm flat|groups|search|fulltext|closed|given [--tasks tasks/<name>-tasks.json] [--split chars] [--stride N] [--first-sample N] [--thinking] [--list-in-tool] [--books handbook|all] [--models a,b] [--samples N] [--limit N] [--parallel N] [--max-requests N] [--cap 60] [--url ...] [--env <.env path>] [--label name]
//        tsx scripts/bookshelf-run.ts --judge <trials.jsonl> [--grader claude-sonnet-5-5|gpt-6.2-sol] [--cap 60]
//        tsx scripts/bookshelf-run.ts --replay <trials.jsonl> [...] [--grader ...]
import { readFileSync, writeFileSync, appendFileSync, existsSync, mkdirSync } from 'node:fs'
import Anthropic from '@anthropic-ai/sdk'
import OpenAI from 'openai'
import { zodOutputFormat } from '@anthropic-ai/sdk/helpers/zod'
import * as z from 'zod/v4'
import { loadCatalog, splitCatalog, baseUri, loadEnv, bm25, record, spent, HANDBOOK, ALL_BOOKS, type Catalog } from './bookshelf-lib.js'

const args = process.argv.slice(2)
const opt = (name: string, fallback?: string) => {
  const at = args.indexOf(`--${name}`)
  return at >= 0 ? args[at + 1] : fallback
}
loadEnv(opt('env'))
const cap = Number(opt('cap', '60'))

type Task = { id: string; isbn: string; key: string[]; also: string[]; question: string }
type Trial = {
  arm: string
  books: string
  model: string
  sample: number
  id: string
  /** Group names opened in the groups arm, queries in the search arm. */
  finds: string[]
  /** Sections listed to the model by open_group or search_sections, in order, with repeats. */
  shown: string[]
  reads: string[]
  cited: string[]
  stop: string
  requests: number
  inputTokens: number
  cacheRead: number
  outputTokens: number
  usd: number
  ms: number
  error?: string
}
type Verdict = { arm: string; books: string; model: string; sample: number; id: string; verdict: 'correct' | 'partial' | 'wrong'; reason: string }

// --tasks picks another task file. Its references are in the file of the same name ending -references.json.
const tasksFile = opt('tasks', 'tasks/bookshelf-tasks.json')!
const tasks = JSON.parse(readFileSync(tasksFile, 'utf8')) as Task[]
const byId = new Map(tasks.map((task) => [task.id, task]))
const accepted = (task: Task) => new Set([...task.key, ...task.also])
const trialKey = (row: { arm: string; books: string; model: string; sample: number; id: string }) => `${row.arm}\t${row.books}\t${row.model}\t${row.sample}\t${row.id}`
const readRows = <T>(file: string) => (existsSync(file) ? readFileSync(file, 'utf8').split('\n').filter(Boolean).map((line) => JSON.parse(line) as T) : [])

const mean = (values: number[]) => (values.length ? (values.reduce((sum, value) => sum + value, 0) / values.length).toFixed(1) : '')
const median = (values: number[]) => [...values].sort((a, b) => a - b)[Math.floor((values.length - 1) / 2)] ?? ''
function summary(trials: Trial[], verdicts: Verdict[]): void {
  const ok = trials.filter((trial) => !trial.error)
  const judged = new Map(verdicts.map((row) => [trialKey(row), row.verdict]))
  const cells = [...new Set(ok.map((trial) => `${trial.books}\t${trial.arm}\t${trial.model}`))]
  console.log('\n| Books | Arm | Model | Trials | Read a key section | First read was one | Cited one | Correct | Partial | Reads | Opens or searches | Requests | Median input tokens | Cost |')
  console.log('| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |')
  for (const cell of cells) {
    const [books, arm, model] = cell.split('\t')
    const rows = ok.filter((trial) => trial.books === books && trial.arm === arm && trial.model === model)
    const hit = (trial: Trial, uris: string[]) => uris.some((uri) => accepted(byId.get(trial.id)!).has(uri))
    const grades = rows.map((trial) => judged.get(trialKey(trial)))
    const graded = grades.filter(Boolean).length
    console.log(
      `| ${books} | ${arm} | ${model} | ${rows.length} | ${rows.filter((t) => hit(t, t.reads)).length} | ${rows.filter((t) => hit(t, t.reads.slice(0, 1))).length} | ${rows.filter((t) => hit(t, t.cited)).length} | ${graded ? `${grades.filter((g) => g === 'correct').length} of ${graded}` : ''} | ${graded ? grades.filter((g) => g === 'partial').length : ''} | ${mean(rows.map((t) => t.reads.length))} | ${mean(rows.map((t) => t.finds.length))} | ${mean(rows.map((t) => t.requests))} | ${median(rows.map((t) => t.inputTokens))} | $${rows.reduce((sum, t) => sum + t.usd, 0).toFixed(2)} |`
    )
  }
  // Where a miss happened: the key section never shown to the model, shown and not read, or read and not cited.
  console.log('\n| Books | Arm | Model | Misses | Key never shown | Shown, not read |')
  console.log('| :-- | :-- | :-- | --: | --: | --: |')
  for (const cell of cells) {
    const [books, arm, model] = cell.split('\t')
    const misses = ok.filter((trial) => trial.books === books && trial.arm === arm && trial.model === model && !trial.reads.some((uri) => accepted(byId.get(trial.id)!).has(uri)))
    const shownIn = (trial: Trial) => arm.endsWith('flat') || trial.shown.some((uri) => accepted(byId.get(trial.id)!).has(uri))
    console.log(`| ${books} | ${arm} | ${model} | ${misses.length} | ${misses.filter((t) => !shownIn(t)).length} | ${misses.filter(shownIn).length} |`)
  }
  // Arms compared task by task: correct answers per task in one arm minus the other, summed over tasks, with a 95%
  // interval from 5,000 resamples of the tasks (seeded, so every replay prints the same interval).
  if (verdicts.length) {
    console.log('\n| Books | Model | Arms | Tasks better, worse, tied | Difference in correct answers | 95% interval |')
    console.log('| :-- | :-- | :-- | :-- | --: | :-- |')
    const groupsOf = [...new Set(cells.map((cell) => cell.split('\t').filter((_, at) => at !== 1).join('\t')))]
    for (const key of groupsOf) {
      const [books, model] = key.split('\t')
      const arms = cells.filter((cell) => cell.startsWith(`${books}\t`) && cell.endsWith(`\t${model}`)).map((cell) => cell.split('\t')[1]!)
      const perTask = (arm: string) => {
        const counts = new Map<string, number>()
        for (const trial of ok.filter((t) => t.books === books && t.arm === arm && t.model === model)) counts.set(trial.id, (counts.get(trial.id) ?? 0) + (judged.get(trialKey(trial)) === 'correct' ? 1 : 0))
        return counts
      }
      for (const [at, a] of arms.entries()) {
        for (const b of arms.slice(at + 1)) {
          const A = perTask(a)
          const B = perTask(b)
          const diffs = [...A.keys()].filter((id) => B.has(id)).map((id) => A.get(id)! - B.get(id)!)
          let state = 1
          const random = () => ((state = (state * 1103515245 + 12345) % 2147483648) / 2147483648)
          const sums = Array.from({ length: 5000 }, () => diffs.reduce((sum) => sum + diffs[Math.floor(random() * diffs.length)]!, 0)).sort((x, y) => x - y)
          console.log(`| ${books} | ${model} | ${a} minus ${b} | ${diffs.filter((d) => d > 0).length}, ${diffs.filter((d) => d < 0).length}, ${diffs.filter((d) => d === 0).length} | ${diffs.reduce((sum, d) => sum + d, 0)} | ${sums[125]} to ${sums[4874]} |`)
        }
      }
    }
  }
  const failed = trials.filter((trial) => trial.error)
  if (failed.length) console.log(`\n${failed.length} trials ended in an error: ${[...new Set(failed.map((trial) => trial.error!.slice(0, 120)))].join(' | ')}`)
}

const anthropic = new Anthropic({ maxRetries: 4 })
const replayAt = args.indexOf('--replay')
const judgeFile = opt('judge')
const judgeSuffix = opt('grader', 'claude-sonnet-5-5') === 'claude-sonnet-5-5' ? '-judge.jsonl' : `-judge-${opt('grader')}.jsonl`

if (replayAt >= 0) {
  const files = args.slice(replayAt + 1).filter((file) => !file.startsWith('--'))
  const trials = files.flatMap((file) => readRows<Trial>(file).slice(1))
  const verdicts = files.flatMap((file) => readRows<Verdict>(file.replace(/\.jsonl$/, judgeSuffix)))
  summary(trials, verdicts)
} else if (judgeFile) {
  const JUDGE = 'You grade answers to engineering questions. You get the question, a reference answer and a reply. Say "correct" when the reply gives the substance of the reference answer, "partial" when it gives part of it or adds a claim that contradicts it, and "wrong" otherwise. Wording does not matter.'
  const Graded = z.object({ verdict: z.enum(['correct', 'partial', 'wrong']), reason: z.string() })
  const references = JSON.parse(readFileSync(tasksFile.replace(/-tasks\.json$/, '-references.json'), 'utf8')) as Record<string, string>
  const answers = new Map(readRows<{ key: string; said: string }>(judgeFile.replace(/\.jsonl$/, '.answers.local.jsonl')).map((row) => [row.key, row.said]))
  // --grader picks the grading model. A gpt-* grader runs through OpenAI's chat completions at reasoning effort low and
  // writes <trials>-judge-<grader>.jsonl; replay reads it with the same --grader.
  const judge = opt('grader', 'claude-sonnet-5-5')!
  const out = judgeFile.replace(/\.jsonl$/, judgeSuffix)
  const done = new Set(readRows<Verdict>(out).map(trialKey))
  const queue = readRows<Trial>(judgeFile).slice(1).filter((trial) => !trial.error && !done.has(trialKey(trial)))
  const openai = judge.startsWith('gpt-') ? new OpenAI() : undefined
  async function grade(content: string): Promise<z.infer<typeof Graded>> {
    if (!openai) {
      const response = await anthropic.messages.parse({ model: judge, max_tokens: 2000, output_config: { effort: 'low', format: zodOutputFormat(Graded) }, system: JUDGE, messages: [{ role: 'user', content }] })
      record('bookshelf-judge', judge, response.usage)
      return response.parsed_output!
    }
    const response = await openai.chat.completions.create({
      model: judge,
      reasoning_effort: 'low',
      messages: [{ role: 'system', content: JUDGE }, { role: 'user', content }],
      response_format: { type: 'json_schema', json_schema: { name: 'graded', strict: true, schema: { type: 'object', additionalProperties: false, properties: { verdict: { type: 'string', enum: ['correct', 'partial', 'wrong'] }, reason: { type: 'string' } }, required: ['verdict', 'reason'] } } }
    })
    const cached = response.usage?.prompt_tokens_details?.cached_tokens ?? 0
    record('bookshelf-judge', judge, { input_tokens: (response.usage?.prompt_tokens ?? 0) - cached, cache_read_input_tokens: cached, output_tokens: response.usage?.completion_tokens ?? 0 })
    return Graded.parse(JSON.parse(response.choices[0]?.message.content ?? '{}'))
  }
  await Promise.all(
    Array.from({ length: 4 }, async () => {
      for (let trial = queue.shift(); trial; trial = queue.shift()) {
        if (spent() >= cap) throw new Error(`spend cap of $${cap} reached`)
        const said = answers.get(trialKey(trial)) ?? ''
        const graded = await grade(`Question: ${byId.get(trial.id)!.question}\n\nReference answer: ${references[trial.id]}\n\nReply: ${said || '(no reply)'}`)
        appendFileSync(out, JSON.stringify({ arm: trial.arm, books: trial.books, model: trial.model, sample: trial.sample, id: trial.id, verdict: graded.verdict, reason: graded.reason } satisfies Verdict) + '\n')
      }
    })
  )
  summary(readRows<Trial>(judgeFile).slice(1), readRows<Verdict>(out))
} else {
  const arm = opt('arm', 'flat')!
  // --thinking sends adaptive thinking with a summarized display, as fast-agent does for Haiku 5.5. Trials record the arm as <arm>-thinking.
  const thinking = args.includes('--thinking')
  // --list-in-tool moves the groups arm's chapter list from the system prompt into open_group's description, where
  // fast-agent's get_group puts it. Trials record the arm with -toollist.
  const listInTool = arm === 'groups' && args.includes('--list-in-tool')
  // --split <chars> splits sections into parts of at most that many characters (bookshelf-lib splitCatalog). Reads, listings and
  // citations of a part are recorded as its section, so the answer key is unchanged. Trials record the arm with -split<chars>.
  const split = Number(opt('split', '0'))
  const armName = `${arm}${thinking ? '-thinking' : ''}${listInTool ? '-toollist' : ''}${split ? `-split${split}` : ''}`
  if (split && arm === 'given') throw new Error('--split does not apply to the given arm')
  if (!['flat', 'groups', 'search', 'fulltext', 'closed', 'given'].includes(arm)) throw new Error('--arm is flat, groups, search, fulltext, closed or given')
  const books = opt('books', 'handbook')!
  const models = opt('models', 'claude-haiku-5-5')!.split(',')
  const samples = Number(opt('samples', '1'))
  const limit = Number(opt('limit', '0'))
  const parallel = Number(opt('parallel', '4'))
  const maxRequests = Number(opt('max-requests', '10'))
  const label = opt('label', `${books}-${arm}`)!
  const url = opt('url', 'http://127.0.0.1:3011/mcp')!
  // --stride N keeps every Nth task, for a spread-out subset.
  const stride = Number(opt('stride', '1'))
  const chosen = (limit ? tasks.slice(0, limit) : tasks).filter((_, at) => at % stride === 0)

  const loaded: Catalog = await loadCatalog(url, books === 'all' ? ALL_BOOKS : [HANDBOOK])
  const catalog = split ? splitCatalog(loaded, split) : loaded
  const search = bm25(catalog.units, arm === 'fulltext')
  const line = (uri: string) => {
    const unit = catalog.byUri.get(uri)!
    return `- ${unit.uri} | ${unit.title}: ${unit.description}`
  }
  const SYSTEM = [
    'You answer engineering questions from the books on this shelf. Each book section is an MCP resource with a book:// URI.',
    'Read the sections you need with read_resource and answer from what they say.',
    'Answer in at most 120 words. End with a line that starts with "Sources:" and lists the URIs of the sections you used.'
  ].join(' ')
  const shelf = catalog.books.map((book) => `- ${book.title}`).join('\n')
  const groupList = catalog.groups.map((group) => `- ${group.name} | ${group.title}: ${group.description}`).join('\n')
  const system =
    arm === 'flat'
      ? `${SYSTEM}\n\nSections:\n${catalog.books.map((book) => `\n# ${book.title}\n${catalog.units.filter((unit) => unit.isbn === book.isbn).map((unit) => line(unit.uri)).join('\n')}`).join('\n')}`
      : arm === 'groups'
        ? `${SYSTEM}\n\nThe sections are grouped by chapter. Call open_group with a group's name to list its sections.${listInTool ? '' : ` Groups:\n${groupList}`}`
        : arm === 'search' || arm === 'fulltext'
          ? `${SYSTEM}\n\nFind sections with search_sections. The books:\n${shelf}`
          : arm === 'given'
            ? 'You answer engineering questions from book sections given with the question. Answer from what they say. Answer in at most 120 words. End with a line that starts with "Sources:" and lists the URIs of the sections you used.'
            : 'You answer engineering questions. Answer in at most 120 words.'
  const tools: Anthropic.Tool[] = [
    { name: 'read_resource', description: "Read a book section's text by its book:// URI.", input_schema: { type: 'object', properties: { uri: { type: 'string' } }, required: ['uri'] } },
    ...(arm === 'groups' ? [{ name: 'open_group', description: `List a group's sections with their URIs and descriptions, by the group's name.${listInTool ? `\n\nGroups:\n${groupList}` : ''}`, input_schema: { type: 'object' as const, properties: { name: { type: 'string' } }, required: ['name'] } }] : []),
    ...(arm === 'search' || arm === 'fulltext'
      ? [{ name: 'search_sections', description: 'Search the sections on the shelf by keywords. Returns URIs, titles and descriptions, best match first: five unless you pass limit, at most 20.', input_schema: { type: 'object' as const, properties: { query: { type: 'string' }, limit: { type: 'integer' } }, required: ['query'] } }]
      : [])
  ]
  const noTools = arm === 'closed' || arm === 'given'
  const groups = new Map(catalog.groups.map((group) => [group.name, group]))

  async function run(model: string, sample: number, task: Task): Promise<{ trial: Trial; said: string }> {
    const trial: Trial = { arm: armName, books, model, sample, id: task.id, finds: [], shown: [], reads: [], cited: [], stop: '', requests: 0, inputTokens: 0, cacheRead: 0, outputTokens: 0, usd: 0, ms: 0 }
    const started = Date.now()
    // In the given arm the key sections count as read.
    const given = arm === 'given' ? task.key.map((uri) => catalog.byUri.get(uri)!) : []
    trial.reads.push(...given.map((unit) => unit.uri))
    const question = given.length ? `${given.map((unit) => `Section ${unit.uri} | ${unit.title}\n\n${unit.text}`).join('\n\n---\n\n')}\n\n---\n\nQuestion: ${task.question}` : task.question
    const messages: Anthropic.MessageParam[] = [{ role: 'user', content: question }]
    let said = ''
    let maxTokens = 4000
    try {
      while (trial.requests < maxRequests) {
        if (spent() >= cap) throw new Error(`spend cap of $${cap} reached`)
        const response = await anthropic.messages.stream({ model, max_tokens: maxTokens, output_config: { effort: 'low' }, ...(thinking ? { thinking: { type: 'adaptive', display: 'summarized' } } : {}), cache_control: { type: 'ephemeral' }, system: [{ type: 'text', text: system, cache_control: { type: 'ephemeral' } }], ...(noTools ? {} : { tools }), messages } as Anthropic.MessageStreamParams).finalMessage()
        trial.requests++
        trial.inputTokens += response.usage.input_tokens + (response.usage.cache_read_input_tokens ?? 0) + (response.usage.cache_creation_input_tokens ?? 0)
        trial.cacheRead += response.usage.cache_read_input_tokens ?? 0
        trial.outputTokens += response.usage.output_tokens
        trial.usd += record('bookshelf-run', model, response.usage)
        trial.stop = response.stop_reason ?? ''
        if (response.stop_reason === 'max_tokens' && maxTokens < 16000) {
          maxTokens *= 4
          continue
        }
        const results: Anthropic.ToolResultBlockParam[] = []
        for (const block of response.content) {
          if (block.type === 'text') said += block.text
          if (block.type !== 'tool_use') continue
          const input = (block.input ?? {}) as { uri?: string; name?: string; query?: string; limit?: number }
          if (block.name === 'read_resource') {
            const unit = catalog.byUri.get(String(input.uri ?? '').trim())
            if (unit) trial.reads.push(baseUri(unit.uri))
            results.push({ type: 'tool_result', tool_use_id: block.id, content: unit ? unit.text! : `No section at ${input.uri}.`, ...(unit ? {} : { is_error: true }) })
          } else if (block.name === 'open_group' && arm === 'groups') {
            const group = groups.get(String(input.name ?? '').trim())
            trial.finds.push(String(input.name ?? ''))
            if (group) trial.shown.push(...group.units.map((unit) => baseUri(unit.uri)))
            results.push({ type: 'tool_result', tool_use_id: block.id, content: group ? group.units.map((unit) => line(unit.uri)).join('\n') : `No group named ${input.name}.`, ...(group ? {} : { is_error: true }) })
          } else if (block.name === 'search_sections' && (arm === 'search' || arm === 'fulltext')) {
            const found = search(String(input.query ?? ''), Math.min(Math.max(Number(input.limit) || 5, 1), 20))
            trial.finds.push(String(input.query ?? ''))
            trial.shown.push(...found.map((unit) => baseUri(unit.uri)))
            results.push({ type: 'tool_result', tool_use_id: block.id, content: found.length ? found.map((unit) => line(unit.uri)).join('\n') : 'No sections match.' })
          } else {
            results.push({ type: 'tool_result', tool_use_id: block.id, content: `No tool named ${block.name}.`, is_error: true })
          }
        }
        if (response.stop_reason !== 'tool_use') break
        messages.push({ role: 'assistant', content: response.content })
        messages.push({ role: 'user', content: results })
      }
    } catch (error) {
      trial.error = error instanceof Anthropic.APIError ? `${error.status} ${error.message}` : String(error)
    }
    const sources = /Sources:(.*)$/is.exec(said)?.[1] ?? ''
    trial.cited = [...new Set((sources.match(/book:\/\/[^\s,;)\]`]+/g) ?? []).map(baseUri))]
    trial.ms = Date.now() - started
    return { trial, said }
  }

  mkdirSync('results/bookshelf', { recursive: true })
  const out = `results/bookshelf/${new Date().toISOString().slice(0, 10)}-${label}.jsonl`
  const answersOut = out.replace(/\.jsonl$/, '.answers.local.jsonl')
  writeFileSync(out, JSON.stringify({ arm: armName, books, url, units: catalog.units.length, groups: catalog.groups.length, tasks: chosen.length, samples, models, maxRequests, effort: 'low', systemWords: system.split(/\s+/).length }) + '\n')
  const queue = models.flatMap((model) => chosen.flatMap((task) => Array.from({ length: samples }, (_, sample) => ({ model, sample: sample + 1 + Number(opt('first-sample', '1')) - 1, task }))))
  const trials: Trial[] = []
  await Promise.all(
    Array.from({ length: parallel }, async () => {
      for (let job = queue.shift(); job; job = queue.shift()) {
        const { trial, said } = await run(job.model, job.sample, job.task)
        trials.push(trial)
        appendFileSync(out, JSON.stringify(trial) + '\n')
        appendFileSync(answersOut, JSON.stringify({ key: trialKey(trial), said }) + '\n')
        const hit = trial.reads.some((uri) => accepted(job.task).has(uri))
        process.stderr.write(`${trial.model} #${trial.sample} ${trial.id}: ${trial.error ?? `${hit ? 'read a key section' : 'missed'}, ${trial.reads.length} reads, ${trial.requests} requests, $${trial.usd.toFixed(3)}`} (total $${spent().toFixed(2)})\n`)
        if (trial.error?.includes('spend cap')) queue.length = 0
      }
    })
  )
  const order = new Map(chosen.map((task, at) => [task.id, at]))
  summary(trials.sort((a, b) => a.model.localeCompare(b.model) || order.get(a.id)! - order.get(b.id)! || a.sample - b.sample), [])
  console.log(`\nRaw trials: ${out}`)
}
