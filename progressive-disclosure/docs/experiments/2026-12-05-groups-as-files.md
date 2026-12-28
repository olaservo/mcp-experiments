---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
date: 2026-12-05
status: not-reviewed
published: false
question: Can a read-only filesystem expose grouped resources, including shared groups and cycles, and what does traversal cost?
---

# Groups as files, 2026-12-05

[All experiments](../results.md) · [Filesystems experiments](../../../filesystems/docs/results.md) · [Bookshelf](2026-12-02-bookshelf-resources.md)

## What was tested

```mermaid
flowchart TD
    setup["A client with file tools needs to browse support policies and read a book section scoped to a group."]
    setup --> generic["List the server’s ordinary resources."] --> measure["Inspect visible paths and compare reads and protocol calls."]
    setup --> groups["Mount groups as directories and resources as files."] --> measure
    class generic baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Can a read-only filesystem expose grouped resources, including shared groups and cycles, and what does traversal cost? |
| Compared | Ordinary resource mount and a read-only Groups backend. On the bookshelf, compare warm traversal and refetching when a lifetime is missing. |
| Server and client | Demo server and a read-only mount and personal-bookshelf with book groups |
| Tasks and samples | Scripted directory listings, section reads, traversal and search. One recorded pass. |
| Models | None |
| Harness | None. The script calls deepagents file operations through a composite backend. |
| Measured | Visible paths, equality of returned text, cycles omitted, method counts and elapsed time |
| Versions | deepagents 0.7.44, MCP Python SDK 2.3.0, Bookshelf `d8e0f5f`, [Groups draft](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) at `dbbb549`. The mount had no recorded commit. |
| Plan | Scripted feasibility check. No precommitted predictions. |
| Check | `python scripts/check-archive.py` checked the summary against the local report on 2026-12-28. |
| Raw data | [Recorded measurements](2026-12-05-groups-as-files.md#recorded-measurements) · [Private report and source](../data-and-traces.md#groups-as-files) |

Results:

- The ordinary mount listed only `readme.md`. The Groups mount reached the same refunds text through support and finance and suppressed a path back to an ancestor.
- A whole-shelf glob listed 405 paths with 60 `groups/get` calls. A search of one book read 124 sections.
- Refetching on missing lifetime added 435 `groups/get` and 141 `groups/list` calls to the search. The section count stayed at 124.

Main limits:

- No model navigated the mount. The observed calls depend on this backend’s cache policy.
- One bookshelf configuration and one demo server. No pagination or per-caller views.

## Details

The mount places group descriptions in `GROUPS.md` and instructions and child descriptions in `GROUP.md`. A scoped tool such as `create_ticket` is named there but cannot be called through a file read. Opening paths through two parents reused the cached billing group. The recorded pair includes fetching the other parent. A group already on a path was omitted.

Reading the foreword through the mount returned the same text as a direct resource read. The client found no `ttlMs` in 63 results. With a 60-second fallback and warm group cache, the Handbook search took 2.3 seconds. With a zero fallback it took 11.7 seconds.

### Recorded measurements

| Operation | Group lists | Group fetches | Resource reads | Observed result |
| :-- | --: | --: | --: | :-- |
| List demo root | 1 | 0 | 0 | Support and finance visible |
| Traverse bookshelf from cold cache | 0 | 60 | 0 | 405 paths in 1.1 seconds |
| Search Handbook, warm group cache | 0 | 0 | 124 | 22 matching files in 2.3 seconds |
| Same search with missing lifetime treated as zero | 141 | 435 | 124 | 11.7 seconds |

## Limits

The timings reflect a local server. The fixed request sequence says nothing about whether an agent would choose that sequence. The shelf itself requires access to the books.

## Check

```bash
python scripts/check-archive.py
```

The command checks the published pilot totals and the arithmetic of the mount comparison. With `--report` and the path to the private report, it also checks the method counts, traversal, shared resource, omitted cycle and timings against the recorded output. This is a record check. No server runs.
