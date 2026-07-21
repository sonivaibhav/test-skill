# Query Performance Rules

Read this before writing SPL. Several rules below are pre-execution checks — they
cannot be applied after a query has already run.

UR access logs are high volume. On this dataset the difference between a compliant
and non-compliant query is often 10× on wall-clock time, and a query that times out
returns partial results that look complete.

## Environment Differences

**Prod has indexed fields. UAT does not.** This changes what a query costs, though
not what it returns.

| Technique | Prod | UAT |
|---|---|---|
| `TERM()` on IDs | Index lookup — fast | Works, still effective |
| Field filter in base search | Index-time filter | Search-time filter, slower |
| Post-pipe `where` filter | Slow | Slow |
| Time window | Dominant filter | Dominant filter, matters more |

Two things follow from this:

**Write one query, default to prod.** The same SPL is correct in both environments.
It is slower in UAT, not wrong. Do not maintain separate UAT queries.

**Narrow the window harder in UAT.** With no index-time filtering, time is doing
almost all the work. UAT volume is lower, so a shorter window usually still answers
the question.

Keep filters in the base search in both environments. In UAT the base search filter
is applied at search time, but it still runs earlier in the pipeline than `| where`
and still reduces what moves downstream.

## Pre-Execution Checks

Run through these before executing. Each is a stop, not a suggestion.

**Is there an `index=` in the base search?**
A bare search scans every index the account can read. Always name the index.

**Is there an `earliest=`?**
An unbounded search on this data times out. Prod default is `earliest=-1h`.

**Is the window within limits?**
Prod beyond 24h needs explicit user confirmation first. Ask before running, not after.

**Any leading wildcards?**
`*foo` forces a full scan. Anchor the term or use `TERM()`.

**Are filters in the base search rather than `| where`?**
See below — this is the most common performance mistake in this pack.

**Is the query being run against UAT?**
If so, narrow the window before running.

## Filter Placement

Push every simple field comparison into the base search.

```spl
# Slow — scans every returned event
index=... earliest=-1h
| where responseMs>5000000

# Fast — filters earlier in the pipeline
index=... responseMs>5000000 earliest=-1h
```

`| where` is correct for two cases only:

- comparing two fields to each other (`| where p95 > p50*3`)
- filtering after an aggregate (`| stats ... | where total > 50`)

Anything else belongs in the base search.

## Field Reduction

Put `| fields` immediately after the base search, before any transform.

This cuts the payload moving between indexers and the search head. `| table` does
not do this — it selects at display time, after the data has already been moved.
Use `| fields` to reduce, `| table` to order for display.

```spl
index=... earliest=-1h
| fields _time, urlPath, httpCode, responseMs
| eval responseSeconds=round(responseMs/1000000, 3)
| fields - responseMs
| table _time, urlPath, httpCode, responseSeconds
```

Default field lists per sourcetype are in the index reference files. Field
reduction matters more in UAT, where less filtering happens upstream.

## High-Cardinality Lookups

Use `TERM()` for ID lookups. It is effective in both environments.

```spl
TERM(abc-123-def)
```

Applies to `profileId`, `traceId`, and `SM_CIGPROFILEID`.

`TERM()` matches on whole indexed tokens. If the value contains characters Splunk
treats as minor breakers (dots, slashes, colons), `TERM()` may not match — fall
back to a quoted field comparison and verify against a known-good value first.

## Aggregates

Use bounded regular searches with `stats` or `timechart`. Keep the window small and
apply selective base-search filters before aggregating.

```spl
index=... sourcetype=... earliest=-1h latest=now
| fields urlPath, httpCode
| stats count by urlPath, httpCode
| sort - count
```

Do not use `tstats`. It depends on indexed fields and accelerated data models,
which do not exist consistently across environments — a `tstats` query that works
in prod returns nothing or errors in UAT. A bounded regular search with a narrow
window and early `| fields` is fast enough here and behaves the same everywhere.

## Never Use `transaction`

`transaction` is memory-bound and truncates silently under pressure. A partial
result is indistinguishable from a complete one, which is worse than an error.

Use `stats` instead:

```spl
| stats earliest(_time) as start, latest(_time) as end,
        values(httpCode) as codes, values(errorMessage) as errors
  by traceId
```

The only case for `transaction` is when event ordering *within* a group matters
and cannot be reconstructed from timestamps. That is rare here.

## Sampling

When exploring rather than aggregating, `| head N` early keeps the search cheap.
Put it as close to the base search as correctness allows.

## Time Is the Dominant Filter

Narrowing the window beats every other optimization on this dataset, and more so
in UAT where there is no index-time filtering to fall back on.

Before restructuring a search, check whether a smaller window answers the question.

When widening is genuinely needed, widen in steps — 1h, then 4h, then 24h — rather
than jumping to a wide window that may time out.

## Cost Reporting

If the base CLI returns scan counts and duration, note them when a query was
expensive. Surfacing cost teaches which queries are worth avoiding and creates
pressure toward better ones.

## Quick Checklist

- [ ] `index=` present
- [ ] `earliest=` present, window within limits
- [ ] Window narrowed further if running against UAT
- [ ] No leading wildcards
- [ ] Simple filters in base search, not `| where`
- [ ] `| fields` immediately after base search
- [ ] `TERM()` for profileId / traceId / SM_CIGPROFILEID
- [ ] No `tstats`
- [ ] No `transaction`
