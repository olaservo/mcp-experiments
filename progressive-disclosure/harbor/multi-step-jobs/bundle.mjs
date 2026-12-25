// Bundles the trial program with the vendored catalog into build/trial.mjs, which the image runs with Node alone, and
// writes build/worlds.json: each job's text and starting state, without its key.
// Run `npm run vendor:full` first: the bundle holds whatever catalog src/vendor has, and the trial refuses the subset.
import { build } from 'esbuild'
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const here = (path) => fileURLToPath(new URL(path, import.meta.url))
const bundle = (name) => build({
  entryPoints: [here(`${name}.ts`)], outfile: here(`build/${name}.mjs`), bundle: true, platform: 'node', format: 'esm', target: 'node24',
  banner: { js: "import { createRequire } from 'node:module'; const require = createRequire(import.meta.url);" },
  logLevel: 'warning',
})
await Promise.all([bundle('trial'), bundle('solve')])
const jobs = JSON.parse(readFileSync(here('../../tasks/multi-step-jobs.json'), 'utf8'))
writeFileSync(here('build/worlds.json'), JSON.stringify(Object.fromEntries(jobs.map(({ id, task, world }) => [id, { task, world }]))))
console.log(`wrote build/ with ${jobs.length} jobs`)
