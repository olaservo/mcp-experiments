---
survey_format: 1
tags:
  - survey-card
  - topic/client-behavior
  - method/observed
  - method/run
date: 2026-12-31
status: not-reviewed
published: true
question: Which ACP agent servers return a valid v2 initialization response when a client requests v2?
---

# ACP v2 negotiation across four agents, 2026-12-31

[All surveys](../../README.md) · [CanIMCP evidence and reproduction steps](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/README.md)

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | The [Agent Client Protocol v2 Preview](https://agentclientprotocol.com/protocol/v2/initialization) lets an agent select a lower version. A client needs to parse the reply using the version the agent selected. |
| Question | Which ACP agent servers return a valid v2 initialization response when a client requests v2? |
| Sample | A developer building a voice bridge needs to know when to switch to the v2 response format and when to keep a v1 path. The sample covers two agents used for voice delegation and two coding adapters available on the test machine. |
| Method | A [Python probe](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/pilot.py) sent one v1 and one v2 initialize request to each endpoint in separate stdio processes. The ACP test kit supplied the requests and checked replies against the selected schema. No model turn was requested. |
| Answers | `Valid v2`: selected 2 and passed the v2 check. `Valid v1 fallback`: selected 1 and passed the v1 check. `Invalid v2`: selected 2 and failed the v2 check. |
| Versions | Tested on Windows on 2026-12-31. Each row gives the agent or adapter version. [ACP test kit 0.6.0](https://github.com/agentclientprotocol/acp-tck/tree/9ac481c8f418471fe53cc3305990cba219f8345c) supplied [these schemas](https://github.com/agentclientprotocol/agent-client-protocol/tree/6cfd016aa671d049c7ae35a0354f09b68168050c/schema). |
| Kept current | Snapshot |
| Check | Each evidence file pairs the offer with the response. Compare protocolVersion in each pair, then run [the offline check](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/README.md#reproduce) to validate the response. |
| Sources | [CanIMCP captures, code and release pins](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/README.md) |

Findings:

- 2 of 4 returned valid v2 replies, Claude Agent ACP and Codex ACP.
- 1 of 4 selected v1 and returned a valid v1 reply, goose.
- 1 of 4 selected v2 but failed the v2 schema check. Both fast-agent releases omitted the required `info` field. See [fast-agent issue #1273](https://github.com/evalstate/fast-agent/issues/1273).
- All four returned valid v1 replies when asked for v1.
- Both valid v2 replies advertised stdio, HTTP and ACP for MCP connections.

Main limits:

- This checks initialization only. Session handling, tools, MCP connections and cancellation were untested.
- These results cover the listed Windows stdio builds. A WebSocket connection or a different adapter version may behave differently.
- The v2 schema is a preview. The checks apply to the pinned revision.

## Servers

| Server | Answer | What it does | Evidence | Read at |
| :-- | :-- | :-- | :-- | :-- |
| Claude Agent ACP | Valid v2 | Selects 1 for v1 and 2 for v2. The v2 reply includes `info` and `capabilities.session.mcp`. | [Exchanges](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/claude-agent-acp.json) | [0.120.1](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.120.1) |
| Codex ACP | Valid v2 | Selects 1 for v1 and 2 for v2. The v2 reply includes `info` and `capabilities.session.mcp`. | [Exchanges](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/codex-acp.json) | [2.18.0](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.18.0) |
| goose | Valid v1 fallback | Selects 1 for both requests and replies with v1 fields. | [Exchanges](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/goose.json) | [1.64.0](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/goose.json) |
| fast-agent | Invalid v2 | Selects 1 for v1. For v2 it returns 2 with `agentInfo` and `agentCapabilities`. The reply lacks `info` and its first authentication method fails validation. [ACP Registry PR #950](https://github.com/agentclientprotocol/registry/pull/950) restored registry checks for fast-agent 0.11.10 after a separate launcher fix. | [First run](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/fast-agent.json) · [Retest](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/fast-agent-0.11.10.json) | [0.11.5](https://pypi.org/project/fast-agent-mcp/0.11.5/) and [0.11.10](https://pypi.org/project/fast-agent-mcp/0.11.10/) |

## Details

The MCP clients in this survey act as ACP servers. The sample counts each endpoint once. The Claude adapter used Claude Agent SDK 0.3.355 and the Codex adapter bundled Codex 0.180.0. The fast-agent 0.11.10 retest produced the same responses as 0.11.5 apart from the agent version.

### Limits

Each offer started a fresh process in an empty working directory with empty client capabilities. The v2 request included client identity. Fast-agent used the passthrough model setting. No provider comparison, login or model call was part of the survey. An advertised transport is a declaration only.

### Check

1. Open a row's evidence. The first object records the v1 offer and the second the v2 offer.
2. Compare `request.params.protocolVersion` and `response.result.protocolVersion`. Read `check.schemaIssues` for the selected version.
3. Follow the [reproduction steps](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/README.md#reproduce) to recompute the checks. The [separate ACP-INIT-004 result](https://github.com/olaservo/canimcp/blob/5f15202783ce6c5ea70b3dcecd26711623950e00/research/acp/2026-12-31/fast-info.json) covers only the required identity field on fast-agent 0.11.5.
