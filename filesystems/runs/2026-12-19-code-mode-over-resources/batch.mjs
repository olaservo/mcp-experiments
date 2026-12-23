// Clean runs: node batch.mjs <model> <tag> <reps>. Skips trials that already have a summary.
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
const [model, tag, reps = "5"] = process.argv.slice(2);
for (let rep = 1; rep <= Number(reps); rep++)
	for (const task of ["log", "tickets"])
		for (const arm of rep % 2 ? ["direct", "codemode"] : ["codemode", "direct"]) {
			const id = `${tag}-${arm}-${task}-${rep}`;
			if (existsSync(`runs/${id}/summary.json`)) continue;
			console.log(execFileSync("node", ["run.mjs", arm, task, id, model], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 }).trim().slice(0, 300));
		}
