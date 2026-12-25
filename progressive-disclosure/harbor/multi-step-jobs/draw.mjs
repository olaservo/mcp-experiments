// Draws the products the jobs are written about: a seeded order over every product of the catalog with six or more tools,
// without the products of the 18 earlier jobs (tasks/workflow-tasks.json). The kinds alternate.
// Usage: npm run vendor:full && node harbor/multi-step-jobs/draw.mjs [how many]
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const SEED = 20261225
const FORGE = join(import.meta.dirname, '../../src/vendor/forge')
const old = new Set(JSON.parse(readFileSync(join(import.meta.dirname, '../../tasks/workflow-tasks.json'), 'utf8')).map((task) => task.product))
const tools = (product) =>
  readdirSync(join(FORGE, product), { recursive: true })
    .filter((file) => /(^|[\\/])tools\.ts$/.test(file))
    .reduce((sum, file) => sum + (readFileSync(join(FORGE, product, file), 'utf8').match(/^ {4}name: "/gm)?.length ?? 0), 0)
const products = readdirSync(FORGE).filter((name) => name !== '_' && statSync(join(FORGE, name)).isDirectory()).sort()
if (products.length < 100) throw new Error('run npm run vendor:full first')
const pool = products.filter((name) => !old.has(name) && tools(name) >= 6)

// mulberry32, as in scripts/write-tasks.ts.
let state = SEED >>> 0
const next = () => {
  state = (state + 0x6d2b79f5) >>> 0
  let t = state
  t = Math.imul(t ^ (t >>> 15), t | 1)
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}
for (let i = pool.length - 1; i > 0; i--) {
  const j = Math.floor(next() * (i + 1))
  ;[pool[i], pool[j]] = [pool[j], pool[i]]
}
const label = (product) => product.replace(/([a-z0-9])([A-Z])/g, '$1 $2').toLowerCase()
console.log(`${pool.length} products in the pool`)
pool.slice(0, Number(process.argv[2] ?? pool.length)).forEach((product, i) => console.log(`${i + 1}. ${product} (${tools(product)} tools) ${i % 2 ? 'cross' : 'single'}: Cloudflare ${label(product)}`))
