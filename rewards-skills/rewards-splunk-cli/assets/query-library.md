# UR and ForgeRock Query Library

Proven queries. Each entry earned its place by being run repeatedly or by
resolving a real incident.

This file is memory, not reference. It grows as investigations happen.

## How to use this file

Before writing new SPL, scan the Index below for something that already answers
the question. **Match on intent, not exact wording** — "traffic by region",
"regional request volume", and "which region is getting hit hardest" are all the
same query.

If nothing matches, write the query, run it, and if it proved useful, append it
here per the format at the bottom.

All queries here are written for **prod**. See Environment Notes before running
any of them against UAT.

## Index

| Query | Answers | Domain |
|---|---|---|
| [Traffic by region](#traffic-by-region) | Current request volume split by region | UR |
| [Error rate by endpoint](#error-rate-by-endpoint) | Which endpoints are failing and how badly | UR |
| [Errors by endpoint and status](#errors-by-endpoint-and-status) | Raw error counts grouped by endpoint | UR |
| [App errors for one profile](#app-errors-for-one-profile) | What went wrong for a specific user | UR |
| [Slow requests](#slow-requests) | Requests exceeding a latency threshold | UR |
| [Latency percentiles by endpoint](#latency-percentiles-by-endpoint) | p50/p95/p99 to separate outliers from systemic slowness | UR |
| [Trace end-to-end](#trace-end-to-end) | Full request path for one traceId | UR |
| [Errors by pod](#errors-by-pod) | Whether an issue is instance-local or app-wide | UR |
| [Recent 5xx trend](#recent-5xx-trend) | When a spike started and whether it is ongoing | UR |
| [ForgeRock trace lookup](#forgerock-trace-lookup) | Auth events behind a UR request | FR |
| [ForgeRock auth outcome mix](#forgerock-auth-outcome-mix) | Whether failures are elevated or normal background | FR |
| [Noise baseline measurement](#noise-baseline-measurement) | Hourly rate for a known-noise pattern | Both |

---

## Traffic by region

**Answers:** Current request volume broken down by region.
**Use when:** Checking whether a traffic shift or regional imbalance explains an
error pattern, or confirming a region is receiving traffic at all after a change.
**Cost:** Medium — scans all access events in the window.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields _time, region, urlPath, httpCode
| stats count by region
| sort - count
```

Split by time to see a shift rather than a snapshot:

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-4h latest=now
| fields _time, region
| timechart span=10m count by region
```

> `region` may not be extracted in every environment. If it returns nothing,
> derive it from the source path — see Environment Notes.

---

## Error rate by endpoint

**Answers:** Which endpoints are failing, as a percentage rather than a raw count.
**Use when:** A raw error count is misleading because endpoints have very
different traffic volumes. 50 errors on a high-traffic endpoint may be healthier
than 5 on a low-traffic one.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields urlPath, httpCode
| eval status=tonumber(httpCode), is_error=if(status>=500, 1, 0)
| stats sum(is_error) as errors, count as total by urlPath
| eval error_rate=round(errors/total*100, 2)
| where total > 50
| sort - error_rate
```

`| where total > 50` filters after the aggregate, which is the correct use of
`| where`. It drops endpoints with too little traffic for a rate to mean anything.

---

## Errors by endpoint and status

**Answers:** Raw counts of 4xx and 5xx grouped by endpoint and status code.
**Use when:** First look at an error report, before knowing which endpoint matters.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields urlPath, httpCode
| eval status=tonumber(httpCode)
| where status>=400
| stats count by urlPath, status
| sort - count
```

---

## App errors for one profile

**Answers:** Application-side errors for a specific user.
**Use when:** A customer reports a problem and you have their profileId.
**Cost:** Low — `TERM()` hits the index directly.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  TERM(<PROFILE_ID>) earliest=-1h latest=now
| fields _time, profileId, restUri, threadname, podName, errorMessage
| sort - _time
```

---

## Slow requests

**Answers:** Requests exceeding a latency threshold, slowest first.
**Use when:** Investigating a latency complaint, or confirming whether slowness is
widespread or a handful of outliers.
**Cost:** Medium — depends how many events clear the threshold.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

`responseMs` is microseconds. 5,000,000 = 5 seconds. The threshold goes in the
base search, not `| where`.

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  responseMs>5000000 earliest=-1h latest=now
| fields _time, urlPath, httpCode, responseMs, SM_CIGPROFILEID, traceId
| eval responseSeconds=round(responseMs/1000000, 3)
| fields - responseMs
| sort - responseSeconds
| head 100
```

> Latency pinned at the same round value across many requests is a timeout,
> not slowness. Identify which layer owns that value.

---

## Latency percentiles by endpoint

**Answers:** p50, p95, and p99 per endpoint.
**Use when:** Distinguishing "a few slow requests" from "this endpoint is slow."
A p50 close to p99 means systemic; a large gap means outliers.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields urlPath, responseMs
| stats p50(responseMs) as p50, p95(responseMs) as p95, p99(responseMs) as p99, count
  by urlPath
| eval p50_s=round(p50/1000000,3), p95_s=round(p95/1000000,3), p99_s=round(p99/1000000,3)
| fields urlPath, count, p50_s, p95_s, p99_s
| sort - p99_s
```

---

## Trace end-to-end

**Answers:** Complete request path across UR app and access logs for one traceId.
**Use when:** You have a traceId from an error and need the full picture before
pivoting to ForgeRock.
**Cost:** Low.
**Provenance:** Standard triage path. Uses `stats` rather than `transaction` —
`transaction` truncates silently and a partial result looks complete.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592
  (sourcetype=cfs_ultimate_rewards_ur_st OR sourcetype=cfs_ultimate_rewards_ur_access_st)
  TERM(<TRACE_ID>) earliest=-1h latest=now
| fields _time, traceId, profileId, SM_CIGPROFILEID, urlPath, restUri, httpCode, responseMs, errorMessage, podName
| stats earliest(_time) as start, latest(_time) as end,
        values(httpCode) as codes, values(errorMessage) as errors,
        values(podName) as pods, max(responseMs) as max_us
  by traceId
| eval duration_s=round(end-start, 3), max_latency_s=round(max_us/1000000, 3)
| fields traceId, start, duration_s, codes, max_latency_s, pods, errors
```

---

## Errors by pod

**Answers:** Error distribution across pods.
**Use when:** Deciding whether to investigate one unhealthy instance or an
application-wide problem. Skew toward one pod means instance health.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  errorMessage=* earliest=-1h latest=now
| fields podName, errorMessage
| stats count by podName
| sort - count
```

Compare against total traffic per pod before concluding — a pod taking more
traffic will show more errors without being unhealthy.

---

## Recent 5xx trend

**Answers:** 5xx volume by endpoint in 10-minute buckets.
**Use when:** Establishing when a spike started and whether it is ongoing or
already recovered. Run this **before** widening the window — it often answers
the question on its own.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-2h latest=now
| fields _time, urlPath, httpCode
| eval status=tonumber(httpCode)
| where status>=500
| timechart span=10m count by urlPath
```

---

## ForgeRock trace lookup

**Answers:** Auth events behind a UR request.
**Use when:** UR access shows a 401 with no corresponding app error, or auth
behavior is otherwise suspected.
**Cost:** Low.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

FR auth precedes the UR request by up to ~10s — widen backward or the event is
missed and it reads as "no auth activity."

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  TERM(<TRACE_ID>) earliest=-1h latest=now
| fields _time, traceId, transactionId, result, message
| sort _time
```

---

## ForgeRock auth outcome mix

**Answers:** Success and failure volume over time, side by side.
**Use when:** Deciding whether a failure count is elevated. A raw failure count
means nothing without the success volume next to it.
**Cost:** Medium.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  earliest=-1h latest=now
| fields _time, result
| timechart span=5m count by result
```

---

## Noise baseline measurement

**Answers:** Hourly rate, peak, and standard deviation for a known-noise pattern.
**Use when:** Filling in a `TBD` baseline in a noise catalog. Run against a
window known to be healthy.
**Cost:** Medium — 7-day window.
**Added:** 2026-07-21 · **Last used:** 2026-07-21 · **Runs:** 1

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=<SOURCETYPE>
  "<PATTERN>" earliest=-7d latest=now
| timechart span=1h count
| stats avg(count) as avg_per_hr, max(count) as peak_per_hr, stdev(count) as stdev
```

See `references/noise/ur.md` for how to turn these numbers into a baseline and
an escalation threshold.

---

## Environment Notes

Queries here are written for **prod**, where fields are indexed. UAT does not
have indexed fields, which changes what works.

**Works the same in both:**
- `TERM()` for profileId, traceId, SM_CIGPROFILEID
- `index=` and `sourcetype=` in the base search
- Time bounds

**Different in UAT:**
- Field filters in the base search (`responseMs>5000000`, `httpCode=502`) are
  applied at search time rather than index time. The query still returns correct
  results, just more slowly. Keep the filter in the base search regardless — it
  is still better than `| where`.
- A field may not be extracted at all. If a query returns nothing in UAT but
  works in prod, check field availability before assuming there is no data.
  Use `rex` to extract when needed.
- UAT app logs may include `USER_SESSION` and `USER_DETAILS`, which do not
  exist in prod. Do not build a prod query around them.

Narrow the time window in UAT to compensate for the slower search. Volume is
lower, so a shorter window still usually answers the question.

---

## Adding an entry

Promote a query when it has been run three times, or once if it resolved an
incident.

Append a section in the format above and add a row to the Index.

Required:
- **Answers** — one line, plain language. This is what gets matched against a
  prompt, so write it the way someone would ask.
- **Use when** — the situation that calls for it, not a restatement of the SPL.
- **Cost** — low, medium, or high.

Include **Provenance** when the query came out of a real incident. Naming the
incident is why someone will trust the query later:

> **Provenance:** Found the 2026-02-12 checkout outage — 502s isolated to a
> single pod, invisible in the endpoint-level aggregate.

Update **Last used** and **Runs** when reusing an entry. If you improve a stored
query, edit it in place and note what changed rather than adding a near-duplicate.

Prune anything not used in a year.
