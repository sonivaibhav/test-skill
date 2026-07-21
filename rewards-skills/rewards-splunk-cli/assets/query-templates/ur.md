# UR Query Starters

Execute through the base CLI:

```bash
python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py search '<SPL>'
```

All templates follow `references/query-performance.md`: filters in the base search,
`| fields` before transforms, `TERM()` for high-cardinality IDs, no leading wildcards,
no `tstats`, no `transaction`.

Show the SPL in your response so it can be copied and run directly. Do not build
Splunk UI deeplinks. The base CLI resolves the environment and host.

Replace `earliest`/`latest` to match the scoped window. Prod default is `-1h`.

**These are written for prod.** They are correct in UAT too, just slower — UAT has
no indexed fields, so base-search filters apply at search time. Narrow the window
before running any of these against UAT.

---

## UR access errors by endpoint

Bounded regular search. Filtering to errors in the base search keeps this cheap
even without indexed fields.

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields urlPath, httpCode
| eval status=tonumber(httpCode)
| where status>=400
| stats count by urlPath, status
| sort - count
```

For all traffic rather than just errors, drop the `| where` and use
`| stats count by urlPath, httpCode`.

---

## UR error rate by endpoint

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

`| where` is correct here — it filters after the aggregate, which is the case it is for.

---

## UR app errors by profileId

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  TERM(<PROFILE_ID>) earliest=-1h latest=now
| fields _time, profileId, restUri, threadname, podName, errorMessage
| sort - _time
```

---

## UR slow requests

Threshold pushed into the base search — `responseMs` is microseconds, so 5,000,000 = 5s.

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  responseMs>5000000 earliest=-1h latest=now
| fields _time, urlPath, httpCode, responseMs, SM_CIGPROFILEID, traceId
| eval responseSeconds=round(responseMs/1000000, 3)
| fields - responseMs
| sort - responseSeconds
| head 100
```

---

## UR latency percentiles by endpoint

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

## UR app/access thread pivot

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  identdRemoteLogicalUsername="<THREAD>" SM_CIGPROFILEID="<PROFILE_ID>"
  earliest=-1h latest=now
| fields _time, urlPath, httpCode, responseMs, traceId
| eval responseSeconds=round(responseMs/1000000, 3)
| fields - responseMs
| sort - _time
```

---

## Trace end-to-end (UR app + access)

Uses `stats`, not `transaction` — see pitfalls.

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

Isolates instance-health issues from application-wide issues.

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  errorMessage=* earliest=-1h latest=now
| fields podName, errorMessage
| stats count by podName
| sort - count
```

---

## Recent 5xx trend by endpoint

Shows recent HTTP 5xx volume by endpoint in 10-minute buckets. Use this before
widening the search window.

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-2h latest=now
| fields _time, urlPath, httpCode
| eval status=tonumber(httpCode)
| where status>=500
| timechart span=10m count by urlPath
```
