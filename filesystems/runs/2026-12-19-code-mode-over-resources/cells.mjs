// Per-cell medians from results.json (clean runs only).
import { readFileSync } from "node:fs";
const { rows } = JSON.parse(readFileSync("results.json", "utf8"));
const cells = {};
for (const r of rows) { if (r.id.startsWith("pilot")) continue; const k = `${r.id.split("-")[0]} ${r.task} ${r.arm}`; (cells[k] ??= []).push(r); }
const med = (a) => { a = [...a].sort((x, y) => x - y); return a[Math.floor(a.length / 2)]; };
console.log("| Model | Task | Arm | Correct | Turns | Input tokens | Output tokens | resources/read calls | MB over MCP |");
console.log("| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: |");
for (const [k, rs] of Object.entries(cells).sort()) {
	const [m, task, arm] = k.split(" ");
	const reads = rs.map((r) => r.reads), lo = Math.min(...reads), hi = Math.max(...reads);
	console.log(`| ${m} 5.5 | ${task} | ${arm} | ${rs.filter((r) => r.correct).length}/${rs.length} | ${med(rs.map((r) => r.turns))} | ${med(rs.map((r) => r.input))} | ${med(rs.map((r) => r.output))} | ${med(reads)}${lo !== hi ? ` (${lo} to ${hi})` : ""} | ${med(rs.map((r) => r.mcpMB))} |`);
}
