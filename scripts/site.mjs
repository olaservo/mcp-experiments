import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import filters from '../room/filters.js'

// The public room reads main between deployments. Never ship the offline catalog.
export function stageRoom(root, catalog, raw) {
  const source = join(root, 'room')
  const site = join(root, '.room-site')
  const room = join(site, 'experiments')
  const html = readFileSync(join(source, 'index.html'), 'utf8')
    .replace('href="../cards.json"', `href="${raw('cards.json')}"`)
    .replaceAll('href="../llms.txt"', 'href="llms.txt"')
    .replaceAll('href="../README.md"', `href="https://github.com/${catalog.repo}"`)
    .replace('class="brand" href="#/" aria-label="Carbon-Based Content experiment room"',
      'class="brand" href="/" aria-label="Carbon-Based Content home"')
  if (html.includes('href="../') || !html.includes('class="brand" href="/"') ||
      !html.includes(raw('cards.json')) || !html.includes('href="llms.txt"')) {
    throw Error('Check the hosted links in room/index.html')
  }

  const files = new Map([
    [join(site, '_redirects'), `/experiments/llms.txt ${raw('llms.txt')} 302\n`],
    [join(room, 'index.html'), html],
    [join(room, 'catalog.js'), 'const roomCatalog = ' + JSON.stringify(filters.published(catalog), null, 2) + ';\n'],
  ])
  for (const name of ['room.css', 'room.js', 'search.js', 'filters.js']) {
    files.set(join(room, name), readFileSync(join(source, name)))
  }

  // Refuse stale or unexpected assets in a reused deployment directory.
  mkdirSync(room, { recursive: true })
  for (const entry of readdirSync(site, { recursive: true, withFileTypes: true })) {
    const path = join(entry.parentPath, entry.name)
    if (entry.isDirectory() && path === room) continue
    if (!entry.isFile() || !files.has(path)) throw Error(`Unexpected site asset: ${relative(site, path)}`)
  }
  for (const [path, data] of files) writeFileSync(path, data)
}
