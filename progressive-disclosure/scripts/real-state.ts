// Seeds, checks and resets the eval account for the real-execution tasks, by hand.
// Usage: tsx scripts/real-state.ts snapshot | reset | seed <task-id> | check <task-id> [<refs.json>] | pilot [<task-id> ...] | oracle [<task-id> ...]
//        | prepare <task-id> <refs-out> | score <task-id> <refs.json> <calls.json> <reply.txt>   (for scripts/real_fast_agent.py)
//   pilot: for each task, reset, seed, run the checks (which should fail before any trial), reset.
//   oracle: the same, with a correct solution (scripts/real/oracle.ts) between seed and checks. Every check should pass.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { Cf, loadCreds } from './real/cf.js'
import { reset, seed, snapshot, type Task } from './real/state.js'
import { runChecks, type Call } from './real/checks.js'
import { solve, solveTurn } from './real/oracle.js'

const tasks = JSON.parse(readFileSync(new URL('../tasks/real-tasks.json', import.meta.url), 'utf8')) as Task[]
const byId = (id: string) => tasks.find((t) => t.id === id) ?? (() => { throw new Error(`no task ${id}`) })()
const cf = new Cf(loadCreds())
const log = (s: string) => console.log(s)
const refsDir = new URL('../results/real/.refs/', import.meta.url)

const [cmd, ...rest] = process.argv.slice(2)
if (cmd === 'snapshot') console.log(JSON.stringify(await snapshot(cf), null, 1))
else if (cmd === 'reset') await reset(cf, log)
else if (cmd === 'seed') {
  const task = byId(rest[0]!)
  const refs = await seed(cf, task, log)
  mkdirSync(refsDir, { recursive: true })
  writeFileSync(new URL(`${task.id}.json`, refsDir), JSON.stringify(refs, null, 1))
} else if (cmd === 'check') {
  const task = byId(rest[0]!)
  const refs = JSON.parse(readFileSync(rest[1] ?? new URL(`${task.id}.json`, refsDir), 'utf8'))
  const r = await runChecks(cf, task, refs, '')
  console.log(JSON.stringify(r, null, 1))
} else if (cmd === 'prepare') {
  // For the trial runner: reset, seed, and write the refs to <out>.
  const task = byId(rest[0]!)
  await reset(cf)
  const refs = await seed(cf, task)
  writeFileSync(rest[1]!, JSON.stringify(refs))
  console.log(JSON.stringify({ ok: true }))
} else if (cmd === 'score') {
  // For the trial runner: score <task> <refs.json> <calls.json> <reply.txt>, printing the result as JSON.
  const task = byId(rest[0]!)
  const [refs, calls] = [rest[1]!, rest[2]!].map((f) => JSON.parse(readFileSync(f, 'utf8')))
  const reply = readFileSync(rest[3]!, 'utf8')
  console.log(JSON.stringify(await runChecks(cf, task, refs, reply, { calls })))
} else if (cmd === 'pilot' || cmd === 'oracle') {
  const ids = rest.length ? rest : tasks.map((t) => t.id)
  for (const id of ids) {
    const task = byId(id)
    console.log(`== ${id}`)
    try {
      await reset(cf)
      const refs = await seed(cf, task, log)
      let replies: string[] = [''], calls: Call[] | undefined
      if (cmd === 'oracle' && task.turns) {
        // Each turn in order, with that turn's own checks right after it.
        replies = []; calls = []
        const memo = {}
        for (let turn = 0; turn < task.turns.length; turn++) {
          const r = await solveTurn(cf, id, refs, turn, memo)
          replies.push(r.reply); calls.push(...r.calls)
          if (task.turnChecks?.[String(turn)]) {
            const t = await runChecks(cf, task, refs, replies, { calls, turn })
            for (const c of t.checks) console.log(`  turn ${turn} ${c.pass ? 'PASS' : 'fail'}${c.soft ? ' (soft)' : ''} ${c.name}: ${c.detail}`)
          }
        }
      } else if (cmd === 'oracle') {
        const r = await solve(cf, id, refs); replies = [r.reply]; calls = r.calls
      }
      const r = await runChecks(cf, task, refs, replies, { pollKvMs: cmd === 'oracle' ? 90_000 : 0, calls })
      if (cmd === 'oracle') console.log(`  ${r.pass ? 'PASSED' : 'FAILED'}`)
      for (const c of r.checks) console.log(`  ${c.pass ? 'PASS' : 'fail'}${c.soft ? ' (soft)' : ''} ${c.name}: ${c.detail}`)
    } catch (e) {
      console.log(`  ERROR ${e instanceof Error ? e.message : e}`)
    }
  }
  await reset(cf, log)
} else {
  console.error('usage: snapshot | reset | seed <id> | check <id> [refs.json] | pilot [ids...]')
  process.exit(2)
}
