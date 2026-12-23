// Score every trial in runs/ against the answer key and print one row per trial and a table per cell.
import { readdirSync, readFileSync, existsSync, writeFileSync } from "node:fs";
import { answerKey } from "./fixtures.mjs";
const key = answerKey();
const want = { log: String(key.hourErrors), tickets: key.loginThisWeek.join(",") };
const norm = (task, a) => task === "log" ? (a ?? "").replace(/[^0-9]/g, "") : (a ?? "").toUpperCase().match(/TCK-\d+/g)?.sort().join(",") ?? "";
const rows = [];
for (const id of readdirSync("runs")) {
	const f = `runs/${id}/summary.json`;
	if (!existsSync(f)) continue;
	const s = JSON.parse(readFileSync(f, "utf8"));
	rows.push({ id, arm: s.arm, task: s.task, model: s.model, correct: norm(s.task, s.answer) === want[s.task], answer: s.answer, turns: s.usage.turns, input: s.usage.input + s.usage.cacheRead + s.usage.cacheWrite, output: s.usage.output, reads: s.mcp.reads, logReads: s.mcp.logReads, ticketReads: s.mcp.ticketReads, mcpMB: +(s.mcp.resultBytes / 1e6).toFixed(2), seconds: Math.round(s.seconds), tools: s.toolCalls });
}
console.table(rows.map(({ tools, model, ...r }) => r));
writeFileSync("results.json", JSON.stringify({ key, rows }, null, 2) + "\n");
