---
name: rewards-splunk-cli
description: "Thin rewards knowledge wrapper over splunk-cli. Use whenever investigating Ultimate Rewards (UR) or ForgeRock (FR) logs in Splunk, correlating UR app/access/auth traces, triaging errors or latency by profileId, tracing a traceId across indexes, or writing rewards-focused SPL. Trigger this even when the user just mentions a rewards error, a slow endpoint, a profileId, or 'check Splunk' without naming a skill. Delegates authentication, instance selection, retries, and command mechanics to splunk-cli."
argument-hint: "Describe the rewards issue (profileId, endpoint, traceId, time window, env)"
---

# Rewards Splunk CLI

Thin wrapper skill for Rewards investigations.

This skill contains rewards domain knowledge only. All execution mechanics are
delegated to the base skill and CLI at:

- Skill: `~/.copilot/skills/splunk-cli/SKILL.md`
- CLI: `python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py`

## Delegation Contract (No Duplication)

The base `splunk-cli` skill is the source of truth for:

- authentication and token handling
- instance selection and cache behavior
- 401 re-auth and retry flow
- command semantics and flags
- dashboard operations

This wrapper owns only:

- rewards index/sourcetype presets
- UR ↔ FR correlation mappings
- rewards-specific pitfalls
- known-noise suppression catalog
- rewards query starter templates

Do not re-implement or fork base CLI behavior in this wrapper.

## When to Use

Use this skill when you need rewards-specific Splunk help for:

- Ultimate Rewards application and access logs
- ForgeRock authentication trace correlation
- user-specific investigations by profileId
- error and latency triage in UR flows

Do not use this skill for generic Splunk operations unrelated to Rewards.
Use `splunk-cli` directly for non-domain-specific tasks.

## Rewards Knowledge Pack

Read the reference file that matches the task — not all of them.

| File | Read when |
|---|---|
| [references/indexes/ur-forgerock.md](./references/indexes/ur-forgerock.md) | Choosing index/sourcetype, or mapping a raw field to a display name |
| [references/correlation/ur-forgerock.md](./references/correlation/ur-forgerock.md) | Pivoting across UR app → UR access → ForgeRock |
| [references/noise/ur-forgerock.md](./references/noise/ur-forgerock.md) | Any time errors are counted or reported — always |
| [references/pitfalls.md](./references/pitfalls.md) | Before finalizing findings — always |
| [assets/query-templates/ur-forgerock.md](./assets/query-templates/ur-forgerock.md) | Starting a new investigation |
| [assets/queries.yaml](./assets/queries.yaml) | Looking for an existing parameterized query |

## Standard Investigation Flow

1. Select the rewards environment and time window (`SPLUNK_ENV`, default `prod`, default `-1h`).
2. Use index/sourcetype presets from the rewards knowledge pack.
3. Execute SPL through the base CLI only.
4. Correlate UR app/access logs, then join with FR traces when needed.
5. Apply the noise catalog — suppress from summary, never from counts.
6. Apply pitfalls checks before final conclusions.
7. Emit output per the Output Contract below.

## Execution Rules

- Always run SPL via the base CLI command:
  `python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py search '<SPL>'`
- Time-bound all queries. Prod defaults to `earliest=-1h`.
  A window greater than 24h on prod requires explicit user confirmation first —
  wide windows on this dataset time out and produce partial results that look complete.
- Never read or print token values.
- Never bypass the base CLI with raw HTTP calls.
- Never hardcode a host. Resolve from `config/environments.yaml` via `SPLUNK_ENV`.

## Query Performance Rules

These matter because UR access logs are high-volume; the difference between a
compliant and non-compliant query here is often 10x on wall-clock time.

- **Filter in the base search, not `| where`.** `| where responseMs>5000000` evaluates
  every returned event. `responseMs>5000000` in the base search filters at the index layer.
  Use `| where` only for comparisons between two fields or post-`stats` filtering.
- **`| fields` immediately after the base search**, before any transform. This cuts the
  map-phase payload moving between indexers and search head. Add `| table` later for display order.
- **`TERM()` for high-cardinality IDs** — profileId, traceId, SM_CIGPROFILEID.
  `TERM(abc-123)` hits the index directly instead of scanning.
- **No leading wildcards.** `*foo` forces a full scan.
- **Prefer `tstats`** for pure counts and aggregates where the data model is accelerated:
  `| tstats count where index=... by urlPath, httpCode`
- **`stats` over `transaction`.** `transaction` is memory-bound and truncates silently
  under pressure — you get a plausible-looking wrong answer. Use
  `| stats earliest(_time) as start, latest(_time) as end, values(httpCode) by traceId`.
- **`| head N` early** when sampling rather than aggregating.

## Output Contract

The person reading this output is usually triaging under time pressure and does not
want raw Splunk field names. Use this exact structure:

```
## Summary
2–3 plain sentences. What happened, where, how bad. No SPL, no raw field names.

## Findings
Table using display names from references/indexes/ur-forgerock.md.
Profile ID — not profileId. Latency (s) — not responseMs.

## Suppressed
N known-noise events (ID ×count, within/above baseline). Omit section if zero.

## Cost
Scanned N events in T seconds.

## Open in Splunk
<deeplink>
```

Rules:

- **Never surface**: `_raw`, `punct`, `splunk_server`, `linecount`, `date_*`, `timestartpos`, `index`, `sourcetype`, `source`, `host`, `eventtype`, `tag`.
- **Always convert `responseMs` to seconds before display.** It is microseconds, not
  milliseconds — see pitfalls. Displaying it raw has produced wrong severity calls before.
- **Always emit the deeplink**, including on zero results and on errors. It lets the
  person verify without another round trip.
- **Hide the SPL by default.** Show it only if the person asks, or if the query returned
  nothing and the SPL is the likely explanation.
- If a finding rests on a field flagged unreliable in pitfalls, say so in one clause
  rather than presenting it as settled.

## One-Click Splunk UI Links

Generate links with the helper rather than hand-encoding:

```bash
python3 ./scripts/splunk_link.py --spl '<SPL>' --env prod
```

If the base CLI returns a job `sid`, prefer linking to the completed job — it shows the
person exactly the result set being described, without re-running the search:

```bash
python3 ./scripts/splunk_link.py --sid <SID> --env prod
```

Keep `earliest` and `latest` in the SPL so the UI opens with a bounded window.

## Scalability Pattern

As new rewards domains are added:

- add one file per domain under `references/indexes/`
- add one correlation file per domain under `references/correlation/`
- add one noise file per domain under `references/noise/`
- add one query template file per domain under `assets/query-templates/`
- append entries to `assets/queries.yaml` with the domain in the `id`

Group by domain, not by index. UR and ForgeRock share `traceId`, so they belong in one
pack. Split a domain out when it gets a separate owner, not when it gains an index.

For a new team entirely: create a sibling wrapper skill (`<team>-splunk-cli`) with the same
layout and the same delegation contract. The base `splunk-cli` skill never changes.

Keep this SKILL.md concise and route detail to reference files.
