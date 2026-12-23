// Prints the card's counts from results.json. Calls no model.
import { readFileSync } from 'node:fs'
const rows = JSON.parse(readFileSync(new URL('results.json', import.meta.url), 'utf8'))
const count = (list, field) => list.filter((row) => row[field]).length
for (const arm of ['before', 'after']) {
  const runs = rows.filter((row) => row.arm === arm)
  console.log(`${arm}: ${runs.length} runs, ${count(runs, 'blames_ireland')} blame Ireland, ${count(runs, 'close_call')} close call, ${count(runs, 'loaded_a_skill')} loaded a skill, ${runs.filter((row) => row.portal_calls > 1).length} called the portal twice`)
}
