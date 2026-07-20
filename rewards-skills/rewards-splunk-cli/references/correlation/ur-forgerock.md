# UR and ForgeRock Correlation Map

## UR App ↔ UR Access

| UR app field | UR access field | Correlation use |
|---|---|---|
| `profileId` | `SM_CIGPROFILEID` | User identity correlation |
| `restUri` | `urlPath` | Endpoint correlation (normalize `restUri` first) |
| `threadname` | `identdRemoteLogicalUsername` | Request/thread correlation |
| `traceId` | `traceId` | Request correlation, and pivot into FR |

## UR Access ↔ ForgeRock

| UR access field | ForgeRock lookup |
|---|---|
| `traceId` | Search value in FR index |

## Timing Skew

Correlated events do not land at the same timestamp. Searching downstream with the
same window as upstream silently drops events and produces a false "no downstream
activity" conclusion.

| Pivot | Skew | Widen by |
|---|---|---|
| UR app → UR access | app precedes access close, up to ~2s | `earliest=$t-2s latest=$t+5s` |
| UR access → ForgeRock | FR auth precedes UR request | `earliest=$t-10s latest=$t+2s` |

When in doubt, widen backward on the auth side and forward on the app side.

## Correlation Order (Recommended)

1. Start with known anchor: profileId, endpoint, error window, or pod.
2. Query UR app logs for error context.
3. Query UR access logs for status and timing context.
4. Use `traceId` to pivot into ForgeRock when auth behavior is relevant.

## Normalization Rules

- Strip `@` prefix from `restUri` before comparing to `urlPath`.
- Treat `profileId` and `SM_CIGPROFILEID` as the same user anchor across UR logs.
- Convert `responseMs` (microseconds) before any latency comparison across sources.

## Failure Signatures

Symptom to likely layer. Use this to pick the next query rather than searching broadly.

| Symptom | Likely layer | Next step |
|---|---|---|
| 401 in UR access, no UR app error | ForgeRock token | Pivot `traceId` to FR index, widen backward 10s |
| Sustained 401 for one profileId | FR session/entitlement | Check FR for that profileId's auth result chain |
| 502/504 with high `responseMs` | Downstream timeout | Check `podName` in app logs, then FR |
| 500 in UR app, 200 in UR access | Async/background path | Access log won't show it — stay in app logs |
| Errors on one `podName` only | Instance health | Compare error rate by pod across the window |
| Endpoint errors across all pods | Deploy or dependency | Compare against deploy window; check downstream |
| Missing access record for known app error | Incomplete access logging | Known gap — do not conclude the request didn't happen |

## Joining Pattern

Prefer `stats` over `transaction`. `transaction` is memory-bound and truncates without
raising an error, so a partial result looks like a complete one.

```spl
index=cfs_digital_ultimate_rewards_aws_89592
  (sourcetype=cfs_ultimate_rewards_ur_st OR sourcetype=cfs_ultimate_rewards_ur_access_st)
  TERM(<TRACE_ID>) earliest=-1h latest=now
| fields _time, traceId, profileId, SM_CIGPROFILEID, urlPath, restUri, httpCode, responseMs, errorMessage
| stats earliest(_time) as start, latest(_time) as end,
        values(httpCode) as codes, values(errorMessage) as errors,
        max(responseMs) as max_us
  by traceId
| eval duration_s=round((end-start),3), max_latency_s=round(max_us/1000000,3)
| fields traceId, start, duration_s, codes, max_latency_s, errors
```

## Known Dead Ends

- Some production access log records are incomplete. A missing access record does not
  prove the request was not served — cross-check app logs before concluding.
- `sm_userdn` meaning has been repurposed historically. Validate against current log
  conventions before using it as an identity anchor.
- UAT field extraction may differ from prod. A field present in prod may need `rex` in UAT.
