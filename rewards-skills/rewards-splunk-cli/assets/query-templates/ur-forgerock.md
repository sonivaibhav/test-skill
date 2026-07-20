# UR and ForgeRock Query Starters

Use these as starter templates and execute through the base CLI.

Generate the UI link with the helper rather than pasting a pre-encoded URL — the helper
resolves the host from `SPLUNK_ENV`, so the same template works for UAT and prod without
a manual host swap:

```bash
python3 ./scripts/splunk_link.py --spl '<SPL>' --env "${SPLUNK_ENV:-prod}"
```

All templates below follow the performance rules in SKILL.md: filters in the base search,
`| fields` before transforms, `TERM()` for high-cardinality IDs, no leading wildcards.

---

## UR access errors by endpoint

Counts only — use `tstats` where the data model is accelerated.

```spl
| tstats count
  where index=cfs_digital_ultimate_rewards_aws_89592
    sourcetype=cfs_ultimate_rewards_ur_access_st
    earliest=-1h latest=now
  by urlPath, httpCode
| sort - count
```

Fallback if `tstats` is unavailable on this data:

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  earliest=-1h latest=now
| fields urlPath, httpCode
| chart count by urlPath, httpCode
```

---

## UR error rate by endpoint

```spl
| tstats count
  where index=cfs_digital_ultimate_rewards_aws_89592
    sourcetype=cfs_ultimate_rewards_ur_access_st
    earliest=-1h latest=now
  by urlPath, httpCode
| eval errors=if(httpCode>=500, count, 0)
| stats sum(errors) as errors, sum(count) as total by urlPath
| eval error_rate=round(errors/total*100, 2)
| where total > 50
| sort - error_rate
```

`| where` is correct here — it filters after the aggregate, which is the case it's for.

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

## ForgeRock trace lookup

Window widened backward — FR auth precedes the UR request. See correlation timing table.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  TERM(<TRACE_ID>) earliest=-1h latest=now
| fields _time, traceId, transactionId, result, message
| sort _time
```

---

## Deploy-window comparison

Compares the current window against the same window a day earlier — separates a real
regression from normal daily variation.

```spl
| tstats count
  where index=cfs_digital_ultimate_rewards_aws_89592
    sourcetype=cfs_ultimate_rewards_ur_access_st
    httpCode>=500 earliest=-2h latest=now
  by _time span=10m, urlPath
| timechart span=10m sum(count) by urlPath
```
