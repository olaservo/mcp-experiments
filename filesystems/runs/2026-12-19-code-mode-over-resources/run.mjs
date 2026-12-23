// Run one trial: node run.mjs <arm: direct|codemode> <task: log|tickets> <trial id> [model]
// Each trial gets a fresh agent dir (mcp.json, sessions) under runs/<id>/ and an empty working
// directory outside the repo, so no AGENTS.md is found above it.
import { spawnSync } from "node:child_process";
import { mkdirSync, readFileSync, readdirSync, writeFileSync, existsSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";

const [arm, task, id, model = "openrouter/anthropic/claude-haiku-5.5"] = process.argv.slice(2);
if (!["direct", "codemode"].includes(arm) || !["log", "tickets"].includes(task) || !id) {
	console.error("usage: node run.mjs direct|codemode log|tickets <id> [model]");
	process.exit(2);
}

const PROMPTS = {
	log: "It is 2026-12-16 15:00 UTC. Customers report they could not log in. The support-data MCP server has our application log. How many ERROR lines in the log mention login in the last hour, from 14:00:00 to 15:00:00 UTC? End your reply with a line `ANSWER: <number>`.",
	tickets: "It is 2026-12-16 15:00 UTC. Customers report they could not log in. The support-data MCP server has our support tickets. Which tickets created this week, since Monday 2026-12-14 00:00 UTC, are about customers who cannot log in or sign in? End your reply with a line `ANSWER: <ticket ids, comma-separated>`.",
};

const here = resolve(".");
const dir = join(here, "runs", id);
const agentDir = join(dir, "agent");
const work = join(process.env.PI_RUN_WORK ?? join(tmpdir(), "pi-codemode-work"), id);
mkdirSync(agentDir, { recursive: true });
mkdirSync(work, { recursive: true });
const wire = join(dir, "wire.jsonl");
const mcp = {
	mcpServers: {
		"support-data": {
			command: "node",
			args: [join(here, "server.mjs")],
			env: { WIRE_LOG: wire },
			...(arm === "direct" ? { exposure: "direct" } : {}),
		},
	},
};
writeFileSync(join(agentDir, "mcp.json"), JSON.stringify(mcp, null, 2));

const key = process.env.OPENROUTER_API_KEY;
if (!key) { console.error("Set OPENROUTER_API_KEY."); process.exit(2); }
const sessionId = `cm-${id}`;
const args = [join(here, "node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js"), "--agent-dir", agentDir, "--model", model, "--session-id", sessionId, "--no-skills", "--no-context-files", "--mode", "json", "-p", PROMPTS[task]];
const started = Date.now();
const res = spawnSync("node", args, { cwd: work, env: { ...process.env, OPENROUTER_API_KEY: key }, encoding: "utf8", timeout: 20 * 60_000, maxBuffer: 512 * 1024 * 1024 });
const seconds = (Date.now() - started) / 1000;
writeFileSync(join(dir, "stdout.jsonl"), res.stdout ?? "");
writeFileSync(join(dir, "stderr.txt"), res.stderr ?? "");

// Session file
function findSession(root) {
	if (!existsSync(root)) return undefined;
	for (const name of readdirSync(root)) {
		const p = join(root, name);
		if (statSync(p).isDirectory()) {
			const f = findSession(p);
			if (f) return f;
		} else if (name.endsWith(".jsonl") && name.includes(sessionId)) return p;
	}
}
const session = findSession(join(agentDir, "sessions"));
const usage = { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, turns: 0 };
const toolCalls = {};
let finalText = "";
if (session) {
	for (const line of readFileSync(session, "utf8").split("\n")) {
		if (!line) continue;
		const e = JSON.parse(line);
		const m = e.message;
		if (e.type !== "message" || m?.role !== "assistant") continue;
		usage.turns++;
		const u = m.usage ?? {};
		usage.input += u.input ?? 0;
		usage.output += u.output ?? 0;
		usage.cacheRead += u.cacheRead ?? 0;
		usage.cacheWrite += u.cacheWrite ?? 0;
		const text = (m.content ?? []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
		if (text) finalText = text;
		for (const c of m.content ?? []) if (c.type === "toolCall") toolCalls[c.name] = (toolCalls[c.name] ?? 0) + 1;
	}
}

const wireLines = existsSync(wire) ? readFileSync(wire, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
const reads = wireLines.filter((w) => w.dir === "in" && w.method === "resources/read");
const lists = wireLines.filter((w) => w.dir === "in" && w.method === "resources/list");
const outBytes = wireLines.filter((w) => w.dir === "out").reduce((s, w) => s + w.bytes, 0);
const answer = finalText.match(/ANSWER:\s*(.+)\s*$/m)?.[1]?.trim();

const summary = { id, arm, task, model, piVersion: "1.10.0", exit: res.status, signal: res.signal, seconds, answer, usage, toolCalls, mcp: { lists: lists.length, reads: reads.length, logReads: reads.filter((r) => r.uri?.endsWith("app.log")).length, ticketReads: reads.filter((r) => r.uri?.includes("/tickets/")).length, resultBytes: outBytes } };
writeFileSync(join(dir, "summary.json"), JSON.stringify(summary, null, 2));
console.log(JSON.stringify(summary));
