// Shared by the bookshelf scripts: the catalog read over MCP from a local personal-bookshelf server, BM25 over unit
// names and descriptions, and the spend ledger.
// The catalog is each book's contents resource (book://<isbn>): one group per chapter heading, one unit per line, with
// the unit's description as the server gives it. A section's description is its first paragraph, from the book. A
// chapter opening's description is the bundle's chapter summary, written by Claude. Unit text is read with
// resources/read and stays in memory. Nothing from a book is written to disk.
// tasks/bookshelf-catalog.json holds a hash of each unit's description and text as served for the 2026-12-02 runs.
// Loading the catalog compares against it and reports every unit that differs, so a reader with their own copy of the
// books can tell whether their catalog is the one the runs used.
import { readFileSync, appendFileSync, existsSync, mkdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client'
import * as z from 'zod/v4'

export const HANDBOOK = '9781806025831'
export const ALL_BOOKS = [HANDBOOK, '9781098119065', '9798341639553', '9798341666931']

export type Unit = { uri: string; isbn: string; group: string; title: string; description: string; text?: string }
export type Group = { name: string; isbn: string; title: string; description: string; units: Unit[] }
export type Catalog = { books: { isbn: string; title: string; source: string }[]; groups: Group[]; units: Unit[]; byUri: Map<string, Unit> }

export function loadEnv(file?: string): void {
  if (!file) return
  for (const line of readFileSync(file, 'utf8').split(/\r?\n/)) {
    const match = /^([A-Z_][A-Z0-9_]*)=(.*)$/.exec(line.trim())
    if (match && process.env[match[1]!] === undefined) process.env[match[1]!] = match[2]!.replace(/^["']|["']$/g, '')
  }
}

const Contents = z.looseObject({ contents: z.array(z.looseObject({ uri: z.string(), text: z.string().optional() })) })

async function read(client: Client, uri: string): Promise<string> {
  const result = (await client.request({ method: 'resources/read', params: { uri } }, Contents)) as z.infer<typeof Contents>
  return result.contents.map((item) => item.text ?? '').join('\n')
}

const slug = (text: string) => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

/** Reads each book's contents and, with `withText`, every unit's text. */
export async function loadCatalog(url: string, isbns: string[], withText = true): Promise<Catalog> {
  const client = new Client({ name: 'bookshelf-eval', version: '0.1.0' }, { versionNegotiation: { mode: 'auto' } })
  await client.connect(new StreamableHTTPClientTransport(new URL(url)))
  const catalog: Catalog = { books: [], groups: [], units: [], byUri: new Map() }
  for (const isbn of isbns) {
    const contents = await read(client, `book://${isbn}`)
    const title = /^# (.+)$/m.exec(contents)?.[1]?.trim() ?? isbn
    const book = slug(title).split('-').slice(0, 3).join('-')
    catalog.books.push({ isbn, title, source: /sha256:([0-9a-f]{64})/.exec(contents)?.[1] ?? '' })
    let group: Group | undefined
    for (const line of contents.split('\n')) {
      const heading = /^## (.+)$/.exec(line)
      if (heading) {
        const number = /^(\d+)\./.exec(heading[1]!)?.[1]
        group = { name: `${book}/${number ? `ch${number.padStart(2, '0')}` : slug(heading[1]!)}`, isbn, title: heading[1]!.trim(), description: '', units: [] }
        catalog.groups.push(group)
        continue
      }
      const entry = /^- (?:\[[^\]]+\] )?(.+?): `(book:\/\/[^`]+)`(?:\. (.*))?$/.exec(line)
      if (!entry || !group) continue
      const unit: Unit = { uri: entry[2]!, isbn, group: group.name, title: entry[1]!.trim(), description: (entry[3] ?? '').trim() }
      if (!group.units.length) group.description = unit.description
      group.units.push(unit)
      catalog.units.push(unit)
      catalog.byUri.set(unit.uri, unit)
    }
  }
  if (withText) for (const unit of catalog.units) unit.text = await read(client, unit.uri)
  await client.close()
  catalog.groups = catalog.groups.filter((group) => group.units.length)
  if (withText) compare(catalog)
  return catalog
}

/**
 * Splits each unit at its subheadings, then at paragraph breaks until every part is at most `maxChars` (a single
 * paragraph longer than that stays whole). A part's URI is the unit's with `~N` appended, its title is its heading or
 * the unit's title with the part number, and its description is its first paragraph, as the server's are, cut at
 * `maxDescription` characters. Units that stay whole keep their URI. Parts are served from the catalog's text.
 */
export function splitCatalog(catalog: Catalog, maxChars: number, maxDescription = 400): Catalog {
  const out: Catalog = { books: catalog.books, groups: [], units: [], byUri: new Map() }
  for (const group of catalog.groups) {
    const units: Unit[] = []
    for (const unit of group.units) {
      const lines = (unit.text ?? '').split('\n')
      const pieces: string[] = []
      let current: string[] = []
      for (const [at, line] of lines.entries()) {
        if (at > 0 && /^#{1,6} /.test(line) && current.join('\n').trim()) {
          pieces.push(current.join('\n'))
          current = []
        }
        current.push(line)
      }
      pieces.push(current.join('\n'))
      const parts: string[] = []
      for (const piece of pieces) {
        let chunk = ''
        for (const paragraph of piece.split(/\n{2,}/)) {
          if (chunk && chunk.length + paragraph.length + 2 > maxChars) {
            parts.push(chunk)
            chunk = ''
          }
          chunk = chunk ? `${chunk}\n\n${paragraph}` : paragraph
        }
        if (chunk.trim()) parts.push(chunk)
      }
      if (parts.length <= 1) {
        units.push(unit)
        continue
      }
      for (const [at, text] of parts.entries()) {
        const heading = /^#{1,6} (.+)$/.exec(text.split('\n')[0] ?? '')?.[1]?.trim()
        const first = text.split(/\n{2,}/).map((block) => block.trim()).find((block) => block && !/^#{1,6} /.test(block)) ?? ''
        const description = first.length > maxDescription ? `${first.slice(0, maxDescription).replace(/\s+\S*$/, '')}…` : first
        units.push({ uri: `${unit.uri}~${at + 1}`, isbn: unit.isbn, group: unit.group, title: heading && heading !== unit.title ? `${unit.title}: ${heading}` : `${unit.title} (part ${at + 1})`, description: description.replace(/\s+/g, ' '), text })
      }
    }
    out.groups.push({ ...group, units })
    for (const unit of units) {
      out.units.push(unit)
      out.byUri.set(unit.uri, unit)
    }
  }
  return out
}

/** The URI of the unit a part was split from. */
export const baseUri = (uri: string) => uri.replace(/~\d+$/, '')

export const FINGERPRINT = 'tasks/bookshelf-catalog.json'
type Fingerprint = { books: { isbn: string; title: string; source: string; units: Record<string, string> }[] }
const unitHash = (unit: Unit) => createHash('sha256').update(`${unit.description}\n${unit.text ?? ''}`).digest('hex').slice(0, 16)

export function fingerprint(catalog: Catalog): Fingerprint {
  return { books: catalog.books.map((book) => ({ ...book, units: Object.fromEntries(catalog.units.filter((unit) => unit.isbn === book.isbn).map((unit) => [unit.uri, unitHash(unit)])) })) }
}

function compare(catalog: Catalog): void {
  if (!existsSync(FINGERPRINT)) return
  const expected = JSON.parse(readFileSync(FINGERPRINT, 'utf8')) as Fingerprint
  const problems: string[] = []
  for (const book of catalog.books) {
    const want = expected.books.find((entry) => entry.isbn === book.isbn)
    if (!want) continue
    if (want.source !== book.source) problems.push(`${book.isbn}: source file sha256 ${book.source.slice(0, 12)}, the runs used ${want.source.slice(0, 12)}`)
    const have = fingerprint(catalog).books.find((entry) => entry.isbn === book.isbn)!.units
    const differ = Object.keys(want.units).filter((uri) => have[uri] !== want.units[uri])
    const extra = Object.keys(have).filter((uri) => !(uri in want.units))
    if (differ.length || extra.length) problems.push(`${book.isbn}: ${differ.length} of ${Object.keys(want.units).length} units missing or different, ${extra.length} not in the runs' catalog (${[...differ, ...extra].slice(0, 5).join(', ')})`)
  }
  process.stderr.write(problems.length ? `The catalog differs from the one the runs used:\n${problems.join('\n')}\n` : `The catalog matches ${FINGERPRINT}.\n`)
}

// BM25 over a unit's title and description, k1 1.2, b 0.75. Tokens are lowercased runs of letters and digits.
const STOP = new Set('a an and are as at be by for from how i in is it of on or that the this to what when which with you your do does can should'.split(' '))
export const tokens = (text: string) => (text.toLowerCase().match(/[a-z0-9]+/g) ?? []).filter((token) => !STOP.has(token))

/** BM25 over each section's title and description, or with `fullText` over its title and text. */
export function bm25(units: Unit[], fullText = false) {
  const docs = units.map((unit) => tokens(fullText ? `${unit.title} ${unit.text}` : `${unit.title} ${unit.description}`))
  const avg = docs.reduce((sum, doc) => sum + doc.length, 0) / docs.length
  const df = new Map<string, number>()
  for (const doc of docs) for (const term of new Set(doc)) df.set(term, (df.get(term) ?? 0) + 1)
  return (query: string, limit: number): Unit[] => {
    const terms = [...new Set(tokens(query))]
    const scored = docs.map((doc, at) => {
      let score = 0
      for (const term of terms) {
        const tf = doc.filter((token) => token === term).length
        if (!tf) continue
        const idf = Math.log(1 + (docs.length - df.get(term)! + 0.5) / (df.get(term)! + 0.5))
        score += (idf * tf * 2.2) / (tf + 1.2 * (0.25 + (0.75 * doc.length) / avg))
      }
      return { at, score }
    })
    return scored.filter((row) => row.score > 0).sort((a, b) => b.score - a.score).slice(0, limit).map((row) => units[row.at]!)
  }
}

// Dollars per million tokens: input, output, cache read, cache write (5 minutes).
const PRICE: Record<string, [number, number, number, number]> = {
  'claude-haiku-5-5': [0.1, 0.5, 0.01, 0.125],
  'claude-sonnet-5-5': [2, 10, 0.1, 2.5],
  'claude-opus-5-5': [4, 20, 0.2, 5],
  'gpt-6.2-sol': [2, 10, 0.1, 0]
}
type Usage = { input_tokens: number; output_tokens: number; cache_read_input_tokens?: number | null; cache_creation_input_tokens?: number | null }
export function cost(model: string, usage: Usage): number {
  const [input, output, read, write] = PRICE[model] ?? [8, 40, 0.8, 10]
  // Haiku 5.5 costs five times as much on requests past 100k prompt tokens.
  const prompt = usage.input_tokens + (usage.cache_read_input_tokens ?? 0) + (usage.cache_creation_input_tokens ?? 0)
  const scale = model === 'claude-haiku-5-5' && prompt > 100_000 ? 5 : 1
  return (scale * (usage.input_tokens * input + usage.output_tokens * output + (usage.cache_read_input_tokens ?? 0) * read + (usage.cache_creation_input_tokens ?? 0) * write)) / 1e6
}

/** The ledger holds one line per paid request: the script, the model and its cost. No content. */
export const LEDGER = 'results/bookshelf/spend.jsonl'
export function spent(): number {
  if (!existsSync(LEDGER)) return 0
  return readFileSync(LEDGER, 'utf8').split('\n').filter(Boolean).reduce((sum, line) => sum + (JSON.parse(line) as { usd: number }).usd, 0)
}
export function record(script: string, model: string, usage: Usage): number {
  mkdirSync('results/bookshelf', { recursive: true })
  const usd = cost(model, usage)
  appendFileSync(LEDGER, JSON.stringify({ at: new Date().toISOString(), script, model, usd: Number(usd.toFixed(6)) }) + '\n')
  return usd
}
