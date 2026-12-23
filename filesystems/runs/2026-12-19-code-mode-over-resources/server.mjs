// A plain MCP server with core resources/list and resources/read only. It serves the tickets and the
// log from fixtures.mjs and appends one JSON line per message to $WIRE_LOG.
import { appendFileSync } from "node:fs";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { ListResourcesRequestSchema, ReadResourceRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { logText, tickets } from "./fixtures.mjs";

const TICKETS = tickets();
const LOG = logText();
const BY_URI = new Map(TICKETS.map((t) => [`file:///tickets/${t.id}.md`, t]));
const LOG_URI = "file:///logs/app.log";
const wireLog = process.env.WIRE_LOG;

const server = new Server({ name: "support-data", version: "1.0.0" }, { capabilities: { resources: {} } });

server.setRequestHandler(ListResourcesRequestSchema, async () => ({
	resources: [
		...TICKETS.map((t) => ({ uri: `file:///tickets/${t.id}.md`, name: t.id, title: t.subject, mimeType: "text/markdown" })),
		{ uri: LOG_URI, name: "app.log", title: "Application log", mimeType: "text/plain", size: Buffer.byteLength(LOG) },
	],
}));

server.setRequestHandler(ReadResourceRequestSchema, async (req) => {
	const { uri } = req.params;
	if (uri === LOG_URI) return { contents: [{ uri, mimeType: "text/plain", text: LOG }] };
	const t = BY_URI.get(uri);
	if (!t) throw new Error(`Resource not found: ${uri}`);
	return { contents: [{ uri, mimeType: "text/markdown", text: t.text }] };
});

const transport = new StdioServerTransport();
if (wireLog) {
	const log = (dir, msg) => {
		const line = JSON.stringify(msg);
		appendFileSync(wireLog, `${JSON.stringify({ t: new Date().toISOString(), dir, id: msg.id, method: msg.method, uri: msg.params?.uri, bytes: Buffer.byteLength(line) })}\n`);
	};
	const send = transport.send.bind(transport);
	transport.send = async (msg) => {
		log("out", msg);
		return send(msg);
	};
	await server.connect(transport);
	const onmessage = transport.onmessage;
	transport.onmessage = (msg, extra) => {
		log("in", msg);
		onmessage?.(msg, extra);
	};
} else {
	await server.connect(transport);
}
