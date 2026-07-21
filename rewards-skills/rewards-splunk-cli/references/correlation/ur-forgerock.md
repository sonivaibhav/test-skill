# UR and ForgeRock Correlation Map

Read this before writing SPL for any question that spans indexes. Two things here
change the query itself: the join keys, and the timing skew.

## UR App ↔ UR Access

| UR app field | UR access field | Correlation use |
|---|---|---|
| `profileId` | `SM_CIGPROFILEID` | User identity correlation |
| `restUri` | `urlPath` | Endpoint correlation — normalize `restUri` first |
| `threadname` | `identdRemoteLogicalUsername` | Request and thread correlation |
| `traceId` | `traceId` | Request correlation, and pivot key into ForgeRock |

## UR Access ↔ ForgeRock

| UR access field | ForgeRock lookup | Notes |
|---|---|---|
| `traceId` | `traceId` | The only key into the FR index |

## Timing Skew

Correlated events do not land at the same timestamp. Searching downstream with the
same window as upstream silently drops events and produces a false "no downstream
activity" conclusion.

| Pivot | Skew | Widen by |
|---|---|---|
| UR app → UR access | app precedes access close, up to ~2s | `earliest=$t-2s latest=$t+5s` |
| UR access → ForgeRock | FR auth precedes UR request, up to ~10s | `earliest=$t-10s latest=$t+2s` |

When in doubt, widen backward on the auth side and forward on the app side.

## Correlation Order (Recommended)

1. Start with a known anchor: profileId, endpoint, error window, or pod.
2. Query UR app logs for error context.
3. Query UR access logs for status and timing context.
4. Use `traceId` to pivot into ForgeRock when auth behavior is relevant.

## Normalization Rules

- Strip the `@` prefix from `restUri` before comparing to `urlPath`.
- Treat `profileId` and `SM_CIGPROFILEID` as the same user anchor across UR logs.
- `SM_UNIVERSALID` carries the same value as `SM_CIGPROFILEID` — do not treat them
  as independent identities.
- Convert `responseMs` (microseconds) before any latency comparison across sources.
- Do not use `sm_userdn` as an identity anchor. It is `X-Forwarded-Host`.

## Failure Signatures

Symptom to likely layer. Use this to pick the next query rather than searching broadly.

| Symptom | Likely layer | Next step |
|---|---|---|
| 401 in UR access, no UR app error | ForgeRock token | Pivot `traceId` to FR index, widen backward 10s |
| Sustained 401 for one profileId | FR session or entitlement | Check FR auth result chain for that profileId |
| 502/504 with high `responseMs` | Downstream timeout | Check `podName` in app logs, then FR |
| Latency pinned at a round number | Timeout, not slowness | Identify which layer owns that timeout value |
| 500 in UR app, 200 in UR access | Async or background path | Access log will not show it — stay in app logs |
| Errors on one `podName` only | Instance health | Compare error rate by pod across the window |
| Endpoint errors across all pods | Deploy or dependency | Compare against deploy window; check downstream |
| Missing access record for known app error | Incomplete access logging | Known gap — do not conclude the request did not happen |

## Joining Pattern

Prefer `stats` over `transaction`. `transaction` is memory-bound and truncates
without raising an error, so a partial result looks like a complete one.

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

## Known Dead Ends

- Some production access log records are incomplete because of a known ingestion
  bug. A missing access record does not prove the request was not served —
  cross-check app logs before concluding.
- `sm_userdn` is `X-Forwarded-Host`, not a user DN. It was repurposed without
  being renamed in Splunk.
- UAT field extraction may differ from prod. A field present in prod may need
  `rex` in UAT, and UAT-only fields like `USER_SESSION` do not exist in prod.
- ForgeRock field names in `references/indexes/forgerock.md` are unverified. If a
  pivot into FR returns nothing, confirm the field names before concluding there
  is no auth activity.
