---
idea_format: 1
tags:
  - idea-card
  - topic/tool-discovery
  - extension/groups
date: 2026-12-23
status: not-reviewed
published: false
question: When more servers offer the same tool than a tool search returns, does the agent still find the copy on the right server?
---

# More copies of a tool than a search returns

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

Closest run: [Three servers with the same tools](../experiments/2026-11-26-three-servers.md)

| | |
| :-- | :-- |
| Question | When more servers offer the same tool than a tool search returns, does the agent still find the copy on the right server? |
| Why it matters | Someone who connects one server for each customer, region or database needs to know whether tool search holds up, or whether they need groups or fewer connections. |
| What we know | In [Three servers with the same tools](../experiments/2026-11-26-three-servers.md), both arms always called the named server. There were three copies of each tool, and the search returns five tools by default, so all three fitted. The search ignores server names, so the copies tied, and ties came back in the order the tools were listed. In three trials the right copy was not returned. The model worked out its name from the others and called it anyway. |
| Expected answer | Search returns the right copy less often once there are more than five. Groups are not affected, because the agent opens the server it wants. If the agent still calls the right copy with twelve servers, by guessing its name, then the missing result does not matter in practice. |
| Rough setup | The same lookups as the closest run, with 3, 6 and 12 copies of the database server. Compare tool search and one group per server. Count calls to the wrong server, searches per task and right answers. |
| Not known yet | How many servers with the same tools people really connect. How ties are broken differs between search tools, so one result may not carry over. |
| Where it came from | The limits of [Three servers with the same tools](../experiments/2026-11-26-three-servers.md) |
