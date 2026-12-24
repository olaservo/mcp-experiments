---
idea_format: 1
tags:
  - idea-card
  - topic/client-behavior
date: 2026-12-23
status: not-reviewed
published: false
question: When a server lets an agent read a range of lines from a resource, does the agent ask for the part it needs, or does it still read the whole file?
---

# Reading part of a large resource

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

Closest run: [Code mode over MCP Resources](../experiments/2026-12-19-code-mode-over-resources.md)

| | |
| :-- | :-- |
| Question | When a server lets an agent read a range of lines from a resource, does the agent ask for the part it needs, or does it still read the whole file? |
| Why it matters | People who write servers and clients for large files, such as logs, need to know whether adding range reads is enough, or whether the model also has to be told to use them. |
| What we know | Core MCP reads a resource whole. In [Code mode over MCP Resources](../experiments/2026-12-19-code-mode-over-resources.md), every trial fetched the whole 9.5 MB log at least once. In our [deepagents prototype](https://github.com/olaservo/deepagents-mcp-resources), a scripted range read of five lines moved about 500 bytes against about 3,500 for the file. In its few live runs the model never asked for a range, but those files were small. |
| Expected answer | Agents ask for a range once the file is too long to show at once, and not before. If they read whole files even then, range reads need guidance or a client that asks for ranges by itself. |
| Rough setup | One task on a log, at three file sizes. Compare whole reads only, range reads offered, and range reads offered with a line of guidance. Count the bytes sent by the server and whether the answer is right. |
| Not known yet | What shape a range read should take in the protocol, and which client to use. Many clients cut long results already, which may hide the difference. |
| Where it came from | The limits of [Code mode over MCP Resources](../experiments/2026-12-19-code-mode-over-resources.md) |
