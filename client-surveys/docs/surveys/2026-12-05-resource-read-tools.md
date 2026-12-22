---
survey_format: 1
tags:
  - survey-card
  - topic/client-behavior
  - method/source-read
  - method/observed
date: 2026-12-05
status: not-reviewed
question: Which clients give the model a tool for reading MCP resources, and is it one of the file tools or a separate one?
---

# Which clients give the model a tool for reading MCP resources, 2026-12-05

[All surveys](../../README.md)

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Asked for the Filesystems working group, which is looking at file-style operations over MCP resources. |
| Question | Which clients give the model a tool for reading MCP resources, and is it one of the file tools or a separate one? |
| Sample | Use case: a server author deciding whether to offer data as resources needs to know which clients let the model read one on its own. 13 clients: 12 open source agent clients and frameworks we keep clones of, and Claude Code. Mastra was read the same day and is left out, because the reading did not settle what its client gives the model. |
| Method | Source read at the commits below. A first pass found tools by name, a second agent read each implementation and checked every claim, and the main corrections were spot-checked. Nothing was run. Claude Code is closed source, so its row is the tool list seen in one session. |
| Answers | `Shared tools`: built-in tools that take a server and a URI, one set for every server. `Per-server tools`: list and read tools generated for each server. `Opt-in tool`: a resource tool that is off by default. `Mounted as files`: no resource tool, and resources appear as a read-only filesystem. `None`: the model cannot read a resource. |
| Versions | Read on 2026-12-05. The commit for each client is in its row. The pi row was corrected on 2026-12-16. |
| Kept current | Snapshot |
| Check | Each Evidence cell links the file and lines at the commit that was read. |
| Sources | The rows below. |

Findings:

- `Shared tools`, 6 of 13: Codex, Kilo Code, opencode, pi, goose and Claude Code.
- `Per-server tools`, 2 of 13: Hermes Agent and OpenClaw.
- `Opt-in tool`, 1 of 13: fast-agent. `Mounted as files`, 1 of 13: VS Code. `None`, 3 of 13: Cline, Zed and deepagents.
- In all 9 clients with a resource tool, it is separate from the file tools. The model has file tools for local paths and resource tools for MCP URIs.
- No resource tool lists a directory, globs, greps, reads a range or writes. Codex, Kilo Code, pi and opencode also list resource templates.
- Codex, Kilo Code and pi use the same three names: `list_mcp_resources`, `list_mcp_resource_templates` and `read_mcp_resource`. opencode uses the first and the last.

Main limits:

- Read from source, not run. No row shows what a model was offered in a live session, except Claude Code's.
- The reading is from 2026-12-05 and these projects change weekly.
- The sample is the clients we keep clones of. It leaves out closed clients such as Cursor, ChatGPT and Claude.ai.

## Clients

| Client | Answer | What it does | Evidence | Read at |
| :-- | :-- | :-- | :-- | :-- |
| Codex | Shared tools | `list_mcp_resources`, `list_mcp_resource_templates` and `read_mcp_resource`, registered whenever an MCP server is configured. Read takes only `server` and `uri`. | [`core/src/tools/spec_plan.rs:1319-1339`](https://github.com/openai/codex/blob/77185392d7d167d9c350eba079904e13eacb0bba/codex-rs/core/src/tools/spec_plan.rs#L1319-L1339) | [`77185392d7`](https://github.com/openai/codex/commit/77185392d7d167d9c350eba079904e13eacb0bba) |
| Kilo Code | Shared tools | The same three tools as Codex, on when a connected server advertises resources. | [`session/tools.ts:42-46`](https://github.com/Kilo-Org/kilocode/blob/15ee0ba1b80d68364d882dd8f84c391b08b283cf/packages/opencode/src/session/tools.ts#L42-L46), [`261-264`](https://github.com/Kilo-Org/kilocode/blob/15ee0ba1b80d68364d882dd8f84c391b08b283cf/packages/opencode/src/session/tools.ts#L261-L264) | [`15ee0ba1b8`](https://github.com/Kilo-Org/kilocode/commit/15ee0ba1b80d68364d882dd8f84c391b08b283cf) |
| opencode | Shared tools | `list_mcp_resources`, which also returns templates, and `read_mcp_resource`. The read description says "Not for local files". Oversized output is truncated and saved to a file the model can read. | [`tool/plugin/mcp-resource.ts:52`](https://github.com/anomalyco/opencode/blob/67e59247f17f44bf631a58db8896f6b590834169/packages/core/src/tool/plugin/mcp-resource.ts#L52) | [`67e59247f1`](https://github.com/anomalyco/opencode/commit/67e59247f17f44bf631a58db8896f6b590834169) |
| pi | Shared tools | The same three tools as Codex, with a `cursor` on the list tools. The default exposure is `codemode`, so the model calls them from scripts it writes unless a server is set to `direct` or `deferred`. | [`extensions/mcp/resources.ts:61-77`](https://github.com/earendil-works/pi/blob/0c09d43a7262fcf1142a0ec0ea54f36bf46cd934/packages/coding-agent/src/extensions/mcp/resources.ts#L61-L77), [`core/mcp-servers.ts:131`](https://github.com/earendil-works/pi/blob/0c09d43a7262fcf1142a0ec0ea54f36bf46cd934/packages/coding-agent/src/core/mcp-servers.ts#L131) | [`0c09d43a7`](https://github.com/earendil-works/pi/commit/0c09d43a7262fcf1142a0ec0ea54f36bf46cd934) |
| goose | Shared tools | `list_resources` and `read_resource` platform tools. | [`platform_extensions/ext_manager.rs:65-66`](https://github.com/aaif-goose/goose/blob/fa09753f35bfbfc42686c79b2f7e59268ceb9e56/crates/goose/src/agents/platform_extensions/ext_manager.rs#L65-L66) | [`fa09753f3`](https://github.com/aaif-goose/goose/commit/fa09753f35bfbfc42686c79b2f7e59268ceb9e56) |
| Claude Code | Shared tools | `ListMcpResourcesTool`, `ReadMcpResourceTool` and `ReadMcpResourceDirTool`. | Observed in one session's tool list, 2026-12-05 | Closed source. Version not recorded. |
| Hermes Agent | Per-server tools | `mcp__<server>__list_resources` and `mcp__<server>__read_resource`, on when the server advertises resources. | [`tools/mcp/schema.py:182-185`](https://github.com/NousResearch/hermes-agent/blob/5578674c9566af37fb24e190cfc236aa2579abb2/tools/mcp/schema.py#L182-L185), [`handlers.py:1071-1095`](https://github.com/NousResearch/hermes-agent/blob/5578674c9566af37fb24e190cfc236aa2579abb2/tools/mcp/handlers.py#L1071-L1095) | [`5578674c95`](https://github.com/NousResearch/hermes-agent/commit/5578674c9566af37fb24e190cfc236aa2579abb2) |
| OpenClaw | Per-server tools | `<server>__resources_list` and `<server>__resources_read`. | [`agent-bundle-mcp-materialize.ts:243-300`](https://github.com/openclaw/openclaw/blob/afd3e8d9ad80d405bd9e8333deb92cacfea60225/src/agents/agent-bundle-mcp-materialize.ts#L243-L300) | [`afd3e8d9ad8`](https://github.com/openclaw/openclaw/commit/afd3e8d9ad80d405bd9e8333deb92cacfea60225) |
| fast-agent | Opt-in tool | One tool, `get_resource`, behind `harness_tools`, which is off by default. It truncates text to 4,000 characters. | [`agents/agent_types.py:119`](https://github.com/evalstate/fast-agent/blob/ccff3c43d6517177d13a8bfa9496abc8c0088fa2/src/fast_agent/agents/agent_types.py#L119), [`core/harness_tools.py:57-77`](https://github.com/evalstate/fast-agent/blob/ccff3c43d6517177d13a8bfa9496abc8c0088fa2/src/fast_agent/core/harness_tools.py#L57-L77) | [`ccff3c43`](https://github.com/evalstate/fast-agent/commit/ccff3c43d6517177d13a8bfa9496abc8c0088fa2) |
| VS Code | Mounted as files | No resource tool. A provider for the `mcp-resource` scheme serves resources as a read-only filesystem, and the user adds them as context. Copilot's `read_file` parses any `scheme:` path as a URI, so it can probably read one. That read was not run. | [`mcpResourceFilesystem.ts:82-216`](https://github.com/microsoft/vscode/blob/d70ca378e048df28af1ac61059254ca30f229131/src/vs/workbench/contrib/mcp/common/mcpResourceFilesystem.ts#L82-L216), [`promptPathRepresentationService.ts:106-108`](https://github.com/microsoft/vscode/blob/d70ca378e048df28af1ac61059254ca30f229131/extensions/copilot/src/platform/prompts/common/promptPathRepresentationService.ts#L106-L108) | [`d70ca378e04`](https://github.com/microsoft/vscode/commit/d70ca378e048df28af1ac61059254ca30f229131) |
| Cline | None | `access_mcp_resource` remains as an enum value and a UI type, with no tool or handler. The only `resources/read` path serves MCP Apps and rejects anything but `ui://`. | [`shared/tools.ts:20`](https://github.com/cline/cline/blob/fa6a3452b84b64cf6b04c59aebdb42f1386c540a/apps/vscode/src/shared/tools.ts#L20), [`mcp/session-apps.ts:92`](https://github.com/cline/cline/blob/fa6a3452b84b64cf6b04c59aebdb42f1386c540a/sdk/packages/core/src/extensions/mcp/session-apps.ts#L92) | [`fa6a3452b`](https://github.com/cline/cline/commit/fa6a3452b84b64cf6b04c59aebdb42f1386c540a) |
| Zed | None | The request types exist and nothing calls them. Resource blocks in tool results are dropped with "Ignoring resource content from tool response". | [`context_server/src/types.rs`](https://github.com/zed-industries/zed/blob/9ad6cc90cd3f943561d02b7221e1ccd1321a97a6/crates/context_server/src/types.rs), [`context_server_registry.rs:438`](https://github.com/zed-industries/zed/blob/9ad6cc90cd3f943561d02b7221e1ccd1321a97a6/crates/agent/src/tools/context_server_registry.rs#L438) | [`9ad6cc90cd`](https://github.com/zed-industries/zed/commit/9ad6cc90cd3f943561d02b7221e1ccd1321a97a6) |
| deepagents | None | The repo has no MCP Resources code. Its file tools route by path prefix to different backends, and none of the backends is an MCP server. | [`backends/composite.py:1`](https://github.com/langchain-ai/deepagents/blob/ad1559a699b3dfee9bbcc707821ebe5536e401c1/libs/deepagents/deepagents/backends/composite.py#L1) | [`ad1559a69`](https://github.com/langchain-ai/deepagents/commit/ad1559a699b3dfee9bbcc707821ebe5536e401c1) |

## Details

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
- Claude Code's row is one session's tool list. Its version was not recorded.
- The reading is from 2026-12-05. The pi row was corrected on 2026-12-16 against the same commit.
- The sample is the clients we keep clones of. Closed clients other than Claude Code are not in it.
- Mastra was read and not placed. Eve was read in a separate note and is not in this table.
- This reading has no source notes on canimcp.io yet, so the rows cite each client's source directly.
- Each client gets the answer for a default install. Settings that change it are in its row.
- The VS Code read of an `mcp-resource:` URI through `read_file` follows from the code and was not run.

## Check

Open the link in a row's Evidence cell. It shows the file at the commit that was read, at the lines cited. To see whether a client has changed since, compare that file with the project's default branch.

The check does not cover the Claude Code row, which has no public source.
