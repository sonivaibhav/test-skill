---
name: rewards-splunk-cli
description: "Rewards domain knowledge wrapper over the splunk-cli base skill. Use whenever investigating Ultimate Rewards (UR) or ForgeRock (FR) logs in Splunk — triaging errors or latency, tracing a profileId or traceId, pivoting between UR app, UR access, and ForgeRock auth logs, or writing rewards SPL. Trigger this even when the user only mentions a rewards error, a slow endpoint, a profileId, a traceId, or says 'check Splunk' without naming a skill. Delegates authentication, environment and host resolution, retries, redaction, and command mechanics to splunk-cli."
argument-hint: "Describe the rewards issue (profileId, endpoint, traceId, time window, env)"
---

# Rewards Splunk CLI

Domain knowledge wrapper for Ultimate Rewards and ForgeRock investigations.

This skill contains rewards domain knowledge only. All execution mechanics are
delegated to the base skill and CLI at:

- Skill: `~/.copilot/skills/splunk-cli/SKILL.md`
- CLI: `python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py`

## Delegation Contract (No Duplication)

The base `splunk-cli` skill is the source of truth for:

- authentication and token handling
- environment selection and host resolution (UAT vs prod)
- instance selection and cache behavior
- 401 re-auth and retry flow
- command semantics and flags
- output redaction
- dashboard operations

This wrapper owns only:

- rewards index and sourcetype presets
- UR and FR field display maps
- cross-index correlation mappings
- rewards-specific noise catalog
- rewards query starter templates and the proven-query library
- query performance rules and output format for rewards work

Do not re-implement or fork base CLI behavior here. Never hardcode a Splunk host
or environment in this skill — the base CLI resolves both.

## When to Use

Use this skill for rewards-specific Splunk help:

- Ultimate Rewards application and access logs
- ForgeRock authentication trace correlation
- user-specific investigations by profileId
- error and latency triage in UR flows

Do not use this skill for generic Splunk operations unrelated to Rewards.
Use `splunk-cli` directly for non-domain-specific tasks.

## Standard Investigation Flow

Follow these steps in order. Each names the file to read at that point. Steps 6
and 7 are the ones most often skipped, and skipping them is what turns a correct
query into a wrong conclusion.

**1. Scope.** Confirm environment and time window. Prod defaults to `earliest=-1h`.
A window beyond 24h on prod needs explicit user confirmation before running.

**2. Presets.** Read the index file for the domain in scope:
- UR → [references/indexes/ur.md](./references/indexes/ur.md)
- ForgeRock → [references/indexes/forgerock.md](./references/indexes/forgerock.md)

Take index, sourcetype, the field display map, and the default output fields from there.

**3. Plan.** If the question spans indexes, or if a symptom is already known, read
[references/correlation/ur-forgerock.md](./references/correlation/ur-forgerock.md)
**before** writing SPL. Two things there change the query itself: the join keys, and
the timing skew. Searching downstream with the same window as upstream drops
correlated events and reads as "no downstream activity." If the symptom is known,
check Failure Signatures in that file to pick the next query rather than searching broadly.

**4. Construct.** Check [assets/query-library.md](./assets/query-library.md) **first** —
if a proven query already answers the question, use it rather than writing new SPL.
Match on intent, not exact wording.

If nothing matches, apply [references/query-performance.md](./references/query-performance.md)
before writing SPL, not after — several rules are pre-execution checks that cannot
be applied retroactively. Start from a template where one fits:
- UR → [assets/query-templates/ur.md](./assets/query-templates/ur.md)
- ForgeRock → [assets/query-templates/forgerock.md](./assets/query-templates/forgerock.md)

**5. Execute.** Through the base CLI only:
```bash
python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py search '<SPL>'
```

**6. Filter.** Read the noise catalog for the domain and apply suppression — always,
even when results look clean:
- UR → [references/noise/ur.md](./references/noise/ur.md)
- ForgeRock → [references/noise/forgerock.md](./references/noise/forgerock.md)

Suppress from the summary, never from the counts. An entry past its `Review by`
date is not suppressed.

**7. Verify.** Run [references/pitfalls.md](./references/pitfalls.md) before drawing
any conclusion — always. This is the step that catches unit errors, repurposed
fields, and incomplete-record traps.

**8. Report.** Format per [references/output-format.md](./references/output-format.md).

**9. Capture.** If this investigation produced a query worth reusing — one that ran
repeatedly, resolved an incident, or improved on a stored query — append it to
[assets/query-library.md](./assets/query-library.md) per the format there. Skip this
for routine one-off lookups. The library only becomes useful if writing back is part
of the flow.

## Reference Index

| File | Read when |
|---|---|
| [references/indexes/ur.md](./references/indexes/ur.md) | Step 2 — UR index, sourcetype, field display map |
| [references/indexes/forgerock.md](./references/indexes/forgerock.md) | Step 2 — FR index, sourcetype, field display map |
| [references/correlation/ur-forgerock.md](./references/correlation/ur-forgerock.md) | Step 3 — cross-index pivots, timing skew, failure signatures |
| [assets/query-library.md](./assets/query-library.md) | Step 4 — check first; step 9 — append proven queries |
| [references/query-performance.md](./references/query-performance.md) | Step 4 — before writing any SPL |
| [assets/query-templates/ur.md](./assets/query-templates/ur.md) | Step 4 — UR starters |
| [assets/query-templates/forgerock.md](./assets/query-templates/forgerock.md) | Step 4 — FR starters |
| [references/noise/ur.md](./references/noise/ur.md) | Step 6 — always, before reporting UR errors |
| [references/noise/forgerock.md](./references/noise/forgerock.md) | Step 6 — always, before reporting FR errors |
| [references/pitfalls.md](./references/pitfalls.md) | Step 7 — always, before concluding |
| [references/output-format.md](./references/output-format.md) | Step 8 — response structure and display rules |

## Execution Rules

- Run SPL via the base CLI only. Never bypass it with raw HTTP calls.
- Time-bound every query. Prod default `earliest=-1h`; beyond 24h needs confirmation.
- Never read or print token values.
- Never hardcode a host or environment. The base CLI resolves these.
- Show the SPL in the response so it can be copied and run directly. Do not
  construct Splunk UI deeplinks.

## Scalability Pattern

Adding a domain to this pack — four files and four table rows:

```
references/indexes/<domain>.md          index, sourcetype, field display map
references/noise/<domain>.md            known ignorable errors
assets/query-templates/<domain>.md      starters
references/correlation/<a>-<b>.md       only if it pivots to another domain
```

Correlation files are named `<upstream>-<downstream>.md` and are shared between
domains rather than owned by one. Everything else is per-domain. Add the new files
to the Reference Index table and to the relevant steps in the flow.

`assets/query-library.md` is shared across all domains — tag each entry with its
domain in the Index table rather than creating a per-domain library.

Adding a team — create a sibling wrapper skill (`<team>-splunk-cli`) with this same
layout and delegation contract. The base `splunk-cli` skill never changes. That
property is what makes this scale past one team.

## Maintenance

| Task | Cadence |
|---|---|
| Regenerate field maps via `fieldsummary` / `metadata`, diff, PR the delta | quarterly |
| Review noise entries past their `Review by` date | at expiry |
| Fill in `TBD` baselines in the noise catalogs | before trusting suppression |
| Promote repeat ad-hoc queries into `assets/query-library.md` | monthly |
| Prune library entries unused for a year | annually |

Two known gaps, both flagged in-file: noise baselines are unmeasured
(`status: unverified`), and ForgeRock field names are unconfirmed against a
`fieldsummary` run.

Keep this SKILL.md as routing and flow. Detail belongs in the reference files.
