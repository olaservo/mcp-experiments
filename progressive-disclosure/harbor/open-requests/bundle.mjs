// Bundles server.ts and the vendored catalog into build/server.mjs, which the image runs with Node alone.
// Run `npm run vendor:full` first: the bundle holds whatever catalog src/vendor has, and the server refuses the subset.
import { build } from 'esbuild'
import { fileURLToPath } from 'node:url'

const here = (path) => fileURLToPath(new URL(path, import.meta.url))
await build({
  entryPoints: [here('server.ts')], outfile: here('build/server.mjs'), bundle: true, platform: 'node', format: 'esm', target: 'node24',
  banner: { js: "import { createRequire } from 'node:module'; const require = createRequire(import.meta.url);" },
  logLevel: 'warning',
})
console.log('wrote build/server.mjs')
