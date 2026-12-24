---
idea_format: 1
tags:
  - idea-card
  - topic/client-behavior
  - extension/skills
date: 2026-12-23
status: not-reviewed
published: false
question: When a client shortens skill descriptions or lists names only, does the model still load the right skill?
---

# Skills listed with less text

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

Closest run: [How clients limit their skills catalog](../surveys/2026-12-13-skill-catalog-limits.md)

| | |
| :-- | :-- |
| Question | When a client shortens skill descriptions or lists names only, does the model still load the right skill? |
| Why it matters | People who write skills could learn how much of a description to count on, and client authors could choose what to cut first when the list gets long. |
| What we know | [How clients limit their skills catalog](../surveys/2026-12-13-skill-catalog-limits.md) found that Codex lists names with no descriptions, Hermes Agent cuts each description at 60 characters, and OpenClaw shortens and then drops them when space runs out. It did not measure what that does to the model. [Many skills](../../../progressive-disclosure/docs/experiments/2026-12-14-many-skills.md), which is planned, changes how many skills there are and how they are grouped. The skills its tasks need always show their full description. |
| Expected answer | Names alone are enough when skills are on different subjects, and fail when two skills are close to each other. If names alone do as well among close neighbours, clients can cut descriptions freely. |
| Rough setup | One set of skills that includes close neighbours, listed four ways: full text, the first 60 characters, a shorter description written for the purpose, and names only. Count how often the right skill is loaded, and how often a wrong one is. |
| Not known yet | Whether to use the real clients, which differ in much more than the list, or one client with four lists. The skill names matter a lot here and need a fair rule. |
| Where it came from | The limits of [How clients limit their skills catalog](../surveys/2026-12-13-skill-catalog-limits.md) |
