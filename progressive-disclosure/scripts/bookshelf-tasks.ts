// Writes the bookshelf tasks: questions whose answer is in one section of a book on the shelf (the MCP Engineering Handbook unless --isbns), in the
// writer's own words. Needs a local personal-bookshelf server with the book on it (see docs/running.md).
// For each sampled section the writer reads the section and writes a question and a short reference answer. A question
// that shares a run of six words with the section is sent back once. Then a second pass lists sections on the whole
// shelf that might also answer it, reads each, and keeps the ones that do as alternates.
// Out: tasks/bookshelf-tasks.json (question, answer key and alternates as URIs) and tasks/bookshelf-references.json
// (reference answers, in the writer's words).
// --isbns takes a comma list of books to sample from (default the Handbook). --per-book N samples N sections per book,
// one chapter at a time, in place of --per-chapter. Ids from books other than the Handbook start with the ISBN's last four digits.
// --model gpt-* writes through OpenAI's chat completions at reasoning effort low. --free-wording drops the rule against
// the section heading and its distinctive terms; the rule against quoting stays. --out sets the file prefix.
// Usage: tsx scripts/bookshelf-tasks.ts [--url http://127.0.0.1:3011/mcp] [--isbns <isbn,...>] [--per-book 13] [--per-chapter 3] [--seed 1] [--model claude-sonnet-5-5] [--free-wording] [--out tasks/bookshelf] [--cap 60] [--env <.env path>]
import { writeFileSync } from 'node:fs'
import Anthropic from '@anthropic-ai/sdk'
import OpenAI from 'openai'
import { zodOutputFormat } from '@anthropic-ai/sdk/helpers/zod'
import * as z from 'zod/v4'
import { loadCatalog, loadEnv, HANDBOOK, ALL_BOOKS, record, spent, tokens, type Unit } from './bookshelf-lib.js'

const args = process.argv.slice(2)
const opt = (name: string, fallback?: string) => {
  const at = args.indexOf(`--${name}`)
  return at >= 0 ? args[at + 1] : fallback
}
loadEnv(opt('env'))
const url = opt('url', 'http://127.0.0.1:3011/mcp')!
const perChapter = Number(opt('per-chapter', '3'))
const isbns = opt('isbns', HANDBOOK)!.split(',')
const perBook = opt('per-book') ? Number(opt('per-book')) : undefined
const seed = Number(opt('seed', '1'))
const model = opt('model', 'claude-sonnet-5-5')!
const cap = Number(opt('cap', '60'))
const freeWording = args.includes('--free-wording')
const outPrefix = opt('out', 'tasks/bookshelf')!

const catalog = await loadCatalog(url, ALL_BOOKS)
const sampled = catalog.units.filter((unit) => isbns.includes(unit.isbn))
const SKIP = /technical requirements|summary|further reading|references|foreword|preface|index|join our|share your|download|other books|stay sharp|unlock/i
const words = (unit: Unit) => (unit.text ?? '').split(/\s+/).length

// A seeded shuffle, so the sample is the same on every run with the same seed.
let state = seed
const random = () => ((state = (state * 1103515245 + 12345) % 2147483648) / 2147483648)
const picks: Unit[] = []
for (const isbn of isbns) {
  const chapters: Unit[][] = []
  for (const group of catalog.groups.filter((group) => group.isbn === isbn && /\/ch\d+$/.test(group.name))) {
    // The chapter opening is left out: its text is the chapter's introduction.
    const eligible = group.units.slice(1).filter((unit) => !SKIP.test(unit.title) && words(unit) >= 300)
    chapters.push(eligible.map((unit) => ({ unit, key: random() })).sort((a, b) => a.key - b.key).map((row) => row.unit))
  }
  if (perBook === undefined) {
    for (const chapter of chapters) picks.push(...chapter.slice(0, perChapter))
    continue
  }
  // One section from each chapter in turn, until the book has its share or runs out.
  const book: Unit[] = []
  for (let round = 0; book.length < perBook && chapters.some((chapter) => chapter.length > round); round++) {
    for (const chapter of chapters) if (book.length < perBook && chapter[round]) book.push(chapter[round])
  }
  picks.push(...book)
}
process.stderr.write(`${picks.length} sections sampled from ${sampled.length} units\n`)

const anthropic = new Anthropic({ maxRetries: 4 })
const openai = model.startsWith('gpt-') ? new OpenAI({ maxRetries: 4 }) : undefined
// OpenAI strict structured outputs need additionalProperties false on every object.
const strict = (node: unknown): unknown => {
  if (Array.isArray(node)) return node.map(strict)
  if (!node || typeof node !== 'object') return node
  const out = Object.fromEntries(Object.entries(node).filter(([key]) => key !== '$schema').map(([key, value]) => [key, strict(value)]))
  return out.type === 'object' ? { ...out, additionalProperties: false } : out
}
async function ask<T extends z.ZodType>(script: string, system: string, user: string, schema: T, cached?: string): Promise<z.infer<T>> {
  if (spent() >= cap) throw new Error(`spend cap of $${cap} reached`)
  if (openai) {
    // OpenAI caches a long shared prefix on its own, so the cached text goes first in the system message.
    const response = await openai.chat.completions.create({
      model,
      reasoning_effort: 'low',
      messages: [{ role: 'system', content: cached ? `${system}\n\n${cached}` : system }, { role: 'user', content: user }],
      response_format: { type: 'json_schema', json_schema: { name: 'out', strict: true, schema: strict(z.toJSONSchema(schema)) as Record<string, unknown> } }
    })
    const read = response.usage?.prompt_tokens_details?.cached_tokens ?? 0
    record(script, model, { input_tokens: (response.usage?.prompt_tokens ?? 0) - read, cache_read_input_tokens: read, output_tokens: response.usage?.completion_tokens ?? 0 })
    return schema.parse(JSON.parse(response.choices[0]?.message.content ?? '{}')) as z.infer<T>
  }
  const response = await anthropic.messages.parse({
    model,
    max_tokens: 4000,
    output_config: { effort: 'low', format: zodOutputFormat(schema) },
    system: cached ? [{ type: 'text', text: system }, { type: 'text', text: cached, cache_control: { type: 'ephemeral' } }] : system,
    messages: [{ role: 'user', content: user }]
  })
  record(script, model, response.usage)
  if (!response.parsed_output) throw new Error(`no parsed output, stop ${response.stop_reason}`)
  return response.parsed_output as z.infer<T>
}

// The Handbook prompt is the one the first task sets were written with. Other books get their title and field in its place.
const writer = (isbn: string) => [
  'You write evaluation questions for a retrieval test. A model will get the question and has to find the one book section that answers it.',
  isbn === HANDBOOK
    ? 'You get one section of the MCP Engineering Handbook. Write one question that an engineer building MCP servers or hosts might ask, whose answer is the specific advice, reasoning or detail this section gives.'
    : `You get one section of the book "${catalog.books.find((book) => book.isbn === isbn)?.title}". Write one question that an engineer working on what this book covers might ask, whose answer is the specific advice, reasoning or detail this section gives.`,
  'Rules:',
  freeWording ? '- Phrase it as the engineer would, from their problem.' : '- Phrase it as the engineer would, from their problem. Do not reuse the section heading, and avoid its distinctive terms where an everyday phrasing exists.',
  '- Do not quote the section. No run of five or more words may come from it.',
  '- Do not mention the book, the author, a chapter or a section.',
  isbn === HANDBOOK ? '- Pick something general MCP knowledge would not settle the same way, so finding this section matters.' : '- Pick something general knowledge of the field would not settle the same way, so finding this section matters.',
  '- One question, one or two sentences.',
  'Also write a reference answer of at most 60 words, in your own words, that a grader can check a reply against.'
].join('\n')
const Written = z.object({ question: z.string(), reference_answer: z.string() })

const run6 = (text: string) => {
  const list = (text.toLowerCase().match(/[a-z0-9']+/g) ?? [])
  return new Set(list.slice(0, -5).map((_, at) => list.slice(at, at + 6).join(' ')))
}
const shared = (question: string, text: string) => {
  const runs = run6(text)
  return [...run6(question)].filter((run) => runs.has(run))
}

const listing = catalog.units.map((unit) => `- ${unit.uri} | ${unit.title}: ${unit.description}`).join('\n')
const FINDER = 'You get a question and a list of book sections with their URIs and descriptions. List the URIs of up to four sections, other than the one named as the source, that might answer the question about as well as the source does. Return an empty list when none would.'
const Found = z.object({ uris: z.array(z.string()) })
const CHECKER = 'You get a question, a reference answer and one book section. Say whether a reader of this section alone could give an answer that matches the reference answer in substance.'
const Checked = z.object({ answers: z.boolean(), reason: z.string() })

type Task = { id: string; isbn: string; key: string[]; also: string[]; question: string; writer: string; shared_with_section: number; terms_in_listing: number }
const tasks: Task[] = []
const references: Record<string, string> = {}
for (const unit of picks) {
  const id = (unit.isbn === HANDBOOK ? '' : `${unit.isbn.slice(-4)}-`) + unit.uri.replace(/^book:\/\/\d+\//, '').replace(/[#/]/g, '-')
  const WRITER = writer(unit.isbn)
  let written = await ask('bookshelf-tasks', WRITER, `Section "${unit.title}" (${unit.uri}):\n\n${unit.text}`, Written)
  let runs = shared(written.question, unit.text!)
  if (runs.length) {
    written = await ask('bookshelf-tasks', WRITER, `Section "${unit.title}" (${unit.uri}):\n\n${unit.text}\n\nYour first question was: ${written.question}\nIt repeats these runs of words from the section: ${runs.join('; ')}. Write it again without them.`, Written)
    runs = shared(written.question, unit.text!)
  }
  const found = await ask('bookshelf-tasks', FINDER, `Source: ${unit.uri}\nQuestion: ${written.question}`, Found, `Sections:\n${listing}`)
  const also: string[] = []
  for (const uri of found.uris.filter((uri) => uri !== unit.uri && catalog.byUri.has(uri)).slice(0, 4)) {
    const other = catalog.byUri.get(uri)!
    const checked = await ask('bookshelf-tasks', CHECKER, `Question: ${written.question}\nReference answer: ${written.reference_answer}\n\nSection "${other.title}" (${uri}):\n\n${other.text}`, Checked)
    if (checked.answers) also.push(uri)
  }
  // The share of the question's terms that appear in the section's title and description, which is what search ranks on.
  const terms = new Set(tokens(written.question))
  const listed = new Set(tokens(`${unit.title} ${unit.description}`))
  tasks.push({ id, isbn: unit.isbn, key: [unit.uri], also, question: written.question, writer: model, shared_with_section: runs.length, terms_in_listing: Number(([...terms].filter((term) => listed.has(term)).length / Math.max(terms.size, 1)).toFixed(2)) })
  references[id] = written.reference_answer
  process.stderr.write(`${id}: ${also.length} alternates, ${runs.length} shared runs, spent $${spent().toFixed(2)}\n`)
}
writeFileSync(`${outPrefix}-tasks.json`, JSON.stringify(tasks, null, 2) + '\n')
writeFileSync(`${outPrefix}-references.json`, JSON.stringify(references, null, 2) + '\n')
process.stderr.write(`${tasks.length} tasks written, spent $${spent().toFixed(2)} in all\n`)
