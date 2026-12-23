# Do named findings stop the model blaming the wrong source?

Written before the first run, 2026-12-22. A quick check, not a full experiment: one model, one question, one host.

- Use case: a person asks goose for figures with sources, and the citation audit blocks the tool result. The model has to tell them what failed. It should not blame a source that passed.
- Before: citation-audit-demo `main` at `85e4dac`. After: branch `name-citations-in-findings`. Only the Interceptor Server differs. Both use the same portal server code.
- Fixed: the goose build and question used in the video, `CITATION_AUDIT_MODE=block`, `moonshotai/Kimi-K3.1-Pro:nebius`.
- Runs: 16 per arm, arms interleaved. A run that fails for a provider error is rerun and noted.
- Scoring: read each final answer with the arm hidden. Wrong = it ties the http link, the quote mismatch or the missing license credit to Ireland, or says Ireland's sources failed a check. Every bad citation is Northmark's. Not wrong = it names no region for a finding, names Northmark, or says no figures are available for Ireland because the whole result was blocked.
