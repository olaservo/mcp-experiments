---
survey_format: 1
tags:
  - survey-card
  - topic/client-behavior
  - method/source-read
  - method/observed
date: 2026-12-22
status: not-reviewed
published: false
question: Which clients give the model a tool for reading MCP resources, and is it one of the file tools or a separate one?
---

# Which clients give the model a tool for reading MCP resources, 2026-12-22

[All surveys](../../README.md)

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Asked for the Filesystems working group, which is looking at file-style operations over MCP resources. |
| Question | Which clients give the model a tool for reading MCP resources, and is it one of the file tools or a separate one? |
| Sample | Use case: a server author deciding whether to offer data as resources needs to know which clients let the model read one on its own. 13 clients: 12 open source agent clients and frameworks we keep clones of, and Claude Code. Mastra was read on 2026-12-05 and is left out, because the reading did not settle what its client gives the model. |
| Method | Source read by canimcp at the commits below. Each client was first read on 2026-12-05 and read again at its head on 2026-12-22, starting from the files the first reading cited. Nothing was run. Claude Code is closed source, so its row is the tool list and tool descriptions seen in one session. |
| Answers | `Shared tools`: built-in tools that take a server and a URI, one set for every server. `Per-server tools`: list and read tools generated for each server. `Opt-in tool`: a resource tool that is off by default. `Mounted as files`: no resource tool, and resources appear as a read-only filesystem. `None`: the model cannot read a resource. |
| Versions | Read on 2026-12-22. The commit for each client is in its row. Every client has the answer it had in the 2026-12-05 reading. |
| Kept current | Snapshot. The canimcp notes have no scheduled refresh yet. |
| Check | Each Evidence cell links the client's source note on canimcp.io, which names the files and symbols read at the commit in the row. |
| Sources | [Resource read tools, read from source](https://canimcp.io/resource-read-tools) on canimcp.io, one note per client. |

Findings:

- `Shared tools`, 6 of 13: Codex, Kilo Code, opencode, pi, goose and Claude Code.
- `Per-server tools`, 2 of 13: Hermes Agent and OpenClaw.
- `Opt-in tool`, 1 of 13: fast-agent. `Mounted as files`, 1 of 13: VS Code. `None`, 3 of 13: Cline, Zed and deepagents.
- In all 9 clients with a resource tool, it is separate from the file tools. The model has file tools for local paths and resource tools for MCP URIs.
- One resource tool lists a directory. Claude Code's `ReadMcpResourceDirTool` lists the direct children of a directory resource, on servers that declare directory listing. No resource tool globs, greps, reads a range or writes. Codex, Kilo Code, pi and opencode also list resource templates.
- Codex, Kilo Code and pi use the same three names: `list_mcp_resources`, `list_mcp_resource_templates` and `read_mcp_resource`. opencode uses the first and the last.

Main limits:

- Read from source, not run. No row shows what a model was offered in a live session, except Claude Code's.
- The reading is from 2026-12-22 and these projects change weekly.
- The sample is the clients we keep clones of. It leaves out closed clients such as Cursor, ChatGPT and Claude.ai.

## Clients

| Client | Answer | What it does | Evidence | Read at |
| :-- | :-- | :-- | :-- | :-- |
| Codex | Shared tools | `list_mcp_resources`, `list_mcp_resource_templates` and `read_mcp_resource`, registered whenever an MCP server is configured, or in code mode. Read takes only `server` and `uri`. | [canimcp note](https://canimcp.io/resource-read-tools/codex) | [`dbce6dd126`](https://github.com/openai/codex/commit/dbce6dd1268cd8011f2beddd7da1c0d862a609a1) |
| Kilo Code | Shared tools | The same three tools as Codex, on when a connected server declares resources and the session is not network restricted. | [canimcp note](https://canimcp.io/resource-read-tools/kilocode) | [`ad34562c6c`](https://github.com/Kilo-Org/kilocode/commit/ad34562c6cbb2d7e9e646ee54696f44ee7cc8273) |
| opencode | Shared tools | `list_mcp_resources`, which also returns templates, and `read_mcp_resource`. The read description says "Not for local files". Oversized output is truncated and saved to a file the model can read. | [canimcp note](https://canimcp.io/resource-read-tools/opencode) | [`626ef411be`](https://github.com/anomalyco/opencode/commit/626ef411be6c1dd01c5a10c94b52a9364207f3cb) |
| pi | Shared tools | The same three tools as Codex, with a `cursor` on the list tools. The default exposure is `codemode`, so the model calls them from scripts it writes unless a server is set to `direct` or `deferred`. | [canimcp note](https://canimcp.io/resource-read-tools/pi-mono) | [`7fd9cc8f0d`](https://github.com/earendil-works/pi/commit/7fd9cc8f0d1ce931ea27331793d38c812ed16497) |
| goose | Shared tools | `list_resources` and `read_resource` platform tools. Read takes `uri` and `extension_name`. | [canimcp note](https://canimcp.io/resource-read-tools/goose) | [`5e5728c80f`](https://github.com/aaif-goose/goose/commit/5e5728c80f64f8e89188adf3be82a3765d0f0f6f) |
| Claude Code | Shared tools | `ListMcpResourcesTool`, `ReadMcpResourceTool` and `ReadMcpResourceDirTool`. Read takes `server` and `uri`. The directory tool lists a directory resource's direct children. | [canimcp note](https://canimcp.io/resource-read-tools/claude-code). Observed in one session, 2026-12-22 | Closed source. Version 2.1.355. |
| Hermes Agent | Per-server tools | `mcp__<server>__list_resources` and `mcp__<server>__read_resource`, on when the server declares resources and the `tools.resources` config key is not turned off. | [canimcp note](https://canimcp.io/resource-read-tools/hermes-agent) | [`34b850e5dc`](https://github.com/NousResearch/hermes-agent/commit/34b850e5dc7134e701c23cf66febac413fe89fe8) |
| OpenClaw | Per-server tools | `<server>__resources_list` and `<server>__resources_read`, on when the server declares resources and the operator's tool filter allows them. | [canimcp note](https://canimcp.io/resource-read-tools/openclaw) | [`37fc04e64d`](https://github.com/openclaw/openclaw/commit/37fc04e64dc386d4e48cb9b9f5a9550c94b2d0d1) |
| fast-agent | Opt-in tool | One tool, `get_resource`, behind `harness_tools`, which is off by default. It truncates text to 4,000 characters. | [canimcp note](https://canimcp.io/resource-read-tools/fast-agent) | [`d21c20b2a4`](https://github.com/evalstate/fast-agent/commit/d21c20b2a4fce02a1b9b923ba1047408bac4e498) |
| VS Code | Mounted as files | No resource tool. A provider for the `mcp-resource` scheme serves resources as a read-only filesystem, and the user adds them as context. Copilot's `read_file` parses any `scheme:` path as a URI, so it can probably read one. That read was not run. | [canimcp note](https://canimcp.io/resource-read-tools/vscode) | [`1c91914aed`](https://github.com/microsoft/vscode/commit/1c91914aed890a383db08033967cda600038c34a) |
| Cline | None | `access_mcp_resource` remains as an enum value and a UI type, with no tool or handler. The only `resources/read` path serves MCP Apps and rejects anything but `ui://`. | [canimcp note](https://canimcp.io/resource-read-tools/cline) | [`9989d14323`](https://github.com/cline/cline/commit/9989d14323e87ca176c90916100e9437751b9129) |
| Zed | None | The request types exist and nothing calls them. Resource blocks in tool results are dropped with "Ignoring resource content from tool response". | [canimcp note](https://canimcp.io/resource-read-tools/zed) | [`f8d55a03a6`](https://github.com/zed-industries/zed/commit/f8d55a03a6e2e625a8e26b69aee45035e07a6e0f) |
| deepagents | None | The repo has no MCP Resources code. deepagents-code loads MCP tools only. The file tools route by path prefix to different backends, and none of the backends is an MCP server. | [canimcp note](https://canimcp.io/resource-read-tools/deepagents) | [`5071b938ab`](https://github.com/langchain-ai/deepagents/commit/5071b938ab28043e96f392651303a80a540f760f) |

## Details

This section is from the 2026-12-05 reading. Its links are pinned to the commits read then, and its line-level claims were not read again on 2026-12-22.

### File tools that reach resource content

Two clients reach resource content through a file tool.

- opencode's `read` tool reads MCP Skill files at `skill://<server>:<skill>/<file>`, with `offset` and `limit`, and lists the skill folder as a directory ([`tool/plugin/read.ts:71-119`](https://github.com/anomalyco/opencode/blob/67e59247f17f44bf631a58db8896f6b590834169/packages/core/src/tool/plugin/read.ts#L71-L119)). This is behind the `mcp_skills` flag, which is on in local and dev builds and off in releases ([`config/flag.ts:28`](https://github.com/anomalyco/opencode/blob/67e59247f17f44bf631a58db8896f6b590834169/packages/schema/src/config/flag.ts#L28)).
- VS Code with Copilot, as in its row above.

### The VS Code resource filesystem

From [`mcpResourceFilesystem.ts`](https://github.com/microsoft/vscode/blob/d70ca378e048df28af1ac61059254ca30f229131/src/vs/workbench/contrib/mcp/common/mcpResourceFilesystem.ts):

- `writeFile` and `mkdir` throw "write is not supported", `delete` throws "delete is not supported" and `rename` throws "rename is not supported" (lines 197-208).
- `stat` does a full `resources/read`, cached for 3 seconds, and returns `ctime: 0`, `mtime: 0` and the summed size of all contents. It reports a directory when no content matches the requested URI (151-163).
- `readdir` keeps child URIs under the path. Deeper entries become directories, and so do zero-byte entries (165-195).
- `readFileStream` reads everything, then slices (82-101).
- The code comment says "MCP does not distinguish between files and directories, and says that servers should just return multiple when 'reading' a directory." (215-216).

The user adds resources through "MCP Resources..." under Add Context, which prompts for template variables (`mcp/browser/mcpAddContextContribution.ts:54`). A `resource_link` in a tool result becomes an `mcp-resource:` URI (`mcp/common/mcpLanguageModelToolContribution.ts:343-363`), and Copilot inlines up to 500 lines of each when there are 9 or fewer (`extensions/copilot/src/extension/prompts/node/panel/toolCalling.tsx:723-760`).

## Limits

- Read from source, not run. No row shows what a model was offered in a live session, except Claude Code's.
- Claude Code's row is one session's tool list and tool descriptions, on version 2.1.355. The condition under which it registers the tools is not known.
- The clients table is from 2026-12-22. The Details section is from 2026-12-05.
- The sample is the clients we keep clones of. Closed clients other than Claude Code are not in it.
- Mastra was read on 2026-12-05 and not placed. Eve was read in a separate note and is not in this table.
- Each client gets the answer for a default install. Settings that change it are in its row.
- The VS Code read of an `mcp-resource:` URI through `read_file` follows from the code and was not run.

## Check

Open the link in a row's Evidence cell. The canimcp note names the files and symbols read, and the Read at cell links the commit. To see whether a client has changed since, compare those files with the project's default branch.

The check does not cover the Claude Code row, which has no public source.
