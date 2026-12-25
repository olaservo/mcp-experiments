// Runs calls against the stand-in with no model, for check_key.py: reads [{task, world, calls, reply}] on stdin and prints
// each end state. A call is {call, input}, with `$2.id` for a field of the second call's result.
import { readFileSync } from 'node:fs'
import { forgeToolsByName } from '../../src/catalog.js'
import { StandIn, fill, type World } from './standin.js'

const runs = JSON.parse(readFileSync(0, 'utf8')) as { task: string; world: World; calls: { call: string; input: any }[]; reply: string }[]
console.log(JSON.stringify(runs.map(({ task, world, calls, reply }) => {
  const standin = new StandIn(forgeToolsByName, world, task)
  const results: unknown[] = []
  // An empty name holds a place, so that later calls still read the right results.
  for (const { call, input } of calls) results.push(!call ? undefined : standin.call(call, fill(input ?? {}, results)).body.result)
  return { ...standin.state(), answer: reply }
})))
