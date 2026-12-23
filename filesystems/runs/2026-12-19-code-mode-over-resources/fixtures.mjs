// Deterministic fixtures for the code mode experiment: support tickets and an application log,
// generated in memory from a seed. `node fixtures.mjs` prints the answer key and sizes.

export const NOW = Date.parse("2026-12-16T15:00:00Z");
export const WEEK_START = Date.parse("2026-12-14T00:00:00Z");
export const HOUR_START = NOW - 3600_000;
const LOG_START = Date.parse("2026-12-13T00:00:00Z");

function rng(seed) {
	let a = seed >>> 0;
	return () => {
		a = (a + 0x6d2b79f5) >>> 0;
		let t = a;
		t = Math.imul(t ^ (t >>> 15), t | 1);
		t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

const pick = (r, xs) => xs[Math.floor(r() * xs.length)];
const iso = (ms) => new Date(ms).toISOString();

const CUSTOMERS = ["Acme Freight", "Brightline Dental", "Cobalt Labs", "Dunmore Books", "Elm Street Bakery", "Fjord Outdoors", "Granite Legal", "Harbor Clinic", "Iris Studio", "Juniper Schools"];

// Login problems, in the words customers use. None of the other tickets mention signing in.
const LOGIN = [
	["Can't log in since this morning", "Our staff get \"invalid credentials\" on the login page even with the right password."],
	["Login page spins forever", "After entering the password the login button spins and nothing happens."],
	["Sign-in fails with SSO", "When we sign in through our identity provider we land back on the sign-in screen."],
	["Locked out of account", "Two of our admins are locked out after a password reset and cannot get back in."],
	["Urgent: team blocked", "Nobody on the night shift could log in to the dashboard, the session expires right after login."],
	["Issue with account access", "Users are asked for a verification code that never arrives, so they cannot complete login."],
	["2FA code rejected", "The authenticator code is rejected every time at sign-in."],
	["Problem since the update", "Since Monday our users cannot sign in on the mobile app, the web login works."],
];
const OTHER = [
	["Invoice shows wrong amount", "The December invoice charges for 12 seats, we have 9."],
	["CSV export missing columns", "The export no longer includes the region column."],
	["Dashboard slow to load", "The reports tab takes over 30 seconds to render."],
	["Feature request: dark mode", "Several staff asked for a dark theme."],
	["Webhook not firing", "Our order webhook stopped receiving events on Friday."],
	["Problem since the update", "Since the update the chart colours on the reports page are all grey."],
	["Urgent: wrong totals", "Weekly totals on the summary page do not match the detail rows."],
	["Issue with account settings", "Changing the time zone in settings does not save."],
	["Email notifications duplicated", "Every alert email arrives twice."],
	["Cannot upload logo", "The branding page rejects our PNG logo."],
];

export function tickets(seed = 1216) {
	const r = rng(seed);
	const out = [];
	const span = NOW - Date.parse("2026-11-02T00:00:00Z");
	for (let i = 0; i < 150; i++) {
		const id = `TCK-${1001 + i}`;
		const created = NOW - Math.floor(r() * span);
		const login = r() < 0.22;
		const [subject, body] = pick(r, login ? LOGIN : OTHER);
		const customer = pick(r, CUSTOMERS);
		const status = pick(r, ["open", "open", "pending", "closed"]);
		const text = `# ${id}: ${subject}\n\nCreated: ${iso(created)}\nCustomer: ${customer}\nStatus: ${status}\n\n${body}\n`;
		out.push({ id, subject, created, login, text });
	}
	return out;
}

// Log lines over 2026-12-13T00:00Z to NOW. Login errors appear throughout, so the last hour has to be
// picked out by timestamp, and WARN login lines and other ERROR lines sit in the same hour.
export function logText(seed = 1216) {
	const r = rng(seed + 1);
	const lines = [];
	let t = LOG_START;
	const services = ["api", "billing", "reports", "auth", "web", "worker"];
	while (true) {
		t += 500 + Math.floor(r() * 4000);
		if (t >= NOW) break;
		const x = r();
		const user = `u${10000 + Math.floor(r() * 90000)}`;
		const req = Math.floor(r() * 1e9).toString(16).padStart(8, "0");
		let line;
		if (x < 0.012) line = `${iso(t)} ERROR auth req=${req} login failed for user=${user}: ${pick(r, ["invalid token", "upstream idp timeout", "session store unavailable"])}`;
		else if (x < 0.025) line = `${iso(t)} WARN auth req=${req} slow login for user=${user} took ${800 + Math.floor(r() * 4000)}ms`;
		else if (x < 0.04) line = `${iso(t)} ERROR ${pick(r, ["billing", "reports", "worker"])} req=${req} ${pick(r, ["job failed: timeout", "db deadlock retried", "render failed"])}`;
		else if (x < 0.06) line = `${iso(t)} INFO auth req=${req} login ok user=${user}`;
		else line = `${iso(t)} INFO ${pick(r, services)} req=${req} ${pick(r, ["GET /api/orders 200", "GET /api/reports 200", "POST /api/events 202", "GET /health 200", "cache hit ratio 0.93", "GET /api/users 200"])} ${Math.floor(r() * 300)}ms`;
		lines.push(line);
	}
	return `${lines.join("\n")}\n`;
}

export function answerKey(seed = 1216) {
	const ts = tickets(seed);
	const loginThisWeek = ts.filter((t) => t.login && t.created >= WEEK_START && t.created <= NOW).map((t) => t.id).sort();
	const log = logText(seed);
	const hourErrors = log.split("\n").filter((l) => {
		if (!l) return false;
		const t = Date.parse(l.slice(0, 24));
		return t >= HOUR_START && t < NOW && / ERROR /.test(l) && /login/i.test(l);
	}).length;
	return { loginThisWeek, hourErrors, logBytes: Buffer.byteLength(log), logLines: log.split("\n").length - 1, tickets: ts.length };
}

if (import.meta.url === `file:///${process.argv[1].replace(/\\/g, "/")}` || process.argv[1]?.endsWith("fixtures.mjs")) {
	console.log(JSON.stringify(answerKey(), null, 2));
}
