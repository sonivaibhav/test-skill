# UR Index Presets

## Index

| Domain | Index | Notes |
|---|---|---|
| UR app and access logs | `cfs_digital_ultimate_rewards_aws_89592` | Primary Ultimate Rewards workload |

## Sourcetypes

| Log type | Sourcetype |
|---|---|
| UR application logs | `cfs_ultimate_rewards_ur_st` |
| UR access logs | `cfs_ultimate_rewards_ur_access_st` |

## Field Display Map

Use the display name in all output. Use the raw name only inside SPL.
If a field is not listed here, either add it or leave it out of output.

### UR application logs (`cfs_ultimate_rewards_ur_st`)

| Raw field | Display name | Join key | Notes |
|---|---|---|---|
| `_time` | Time | | |
| `profileId` | Profile ID | yes | Use `TERM()` — high cardinality |
| `restUri` | Endpoint | | Has `@` prefix; strip before comparing to `urlPath` |
| `threadname` | Thread | yes | Maps to `identdRemoteLogicalUsername` in access logs |
| `podName` | Pod | | |
| `errorMessage` | Error | | |
| `traceId` | Trace ID | yes | Pivot key into ForgeRock |

### UR access logs (`cfs_ultimate_rewards_ur_access_st`)

| Raw field | Display name | Join key | Notes |
|---|---|---|---|
| `_time` | Time | | |
| `urlPath` | Endpoint | | Compare against normalized `restUri` |
| `httpCode` | HTTP Status | | |
| `responseMs` | Latency (s) | | **Microseconds.** Divide by 1,000,000 before display |
| `SM_CIGPROFILEID` | Profile ID | yes | Same user anchor as `profileId` |
| `SM_UNIVERSALID` | Profile ID | yes | Carries the same value as `SM_CIGPROFILEID` — not a separate identity |
| `identdRemoteLogicalUsername` | Thread | yes | Maps to `threadname` in app logs |
| `traceId` | Trace ID | yes | Pivot key into ForgeRock |
| `sm_userdn` | Forwarded Host | | Actually `X-Forwarded-Host`. Repurposed but not renamed. **Not** a user identity field |

## Suppress From All Output

`_raw`, `punct`, `splunk_server`, `linecount`, `date_*`, `timestartpos`,
`index`, `sourcetype`, `source`, `host`, `eventtype`, `tag`

## Default Output Fields

Emit `| fields` from these lists unless the task calls for something else.

- **UR app:** `_time, profileId, restUri, threadname, podName, errorMessage`
- **UR access:** `_time, urlPath, httpCode, responseMs, SM_CIGPROFILEID, traceId`

## Environment Differences

UAT and prod do not extract identically. Confirm before assuming a field exists.

- UAT app logs may include `USER_SESSION` and `USER_DETAILS`. These do not
  necessarily exist in production — do not build a prod query around them.
- A field auto-extracted in prod may need `rex` in UAT.
- A query that works in prod can silently return nothing in UAT.

## Typical Environment Source Patterns

- Prod UR app: `/var/log/prod-<region>-ur1-web/ur.log`
- Prod UR access: `/var/log/prod-<region>-ur1-web/ur-access.log`
- UAT UR app: `/var/log/test-<region>-ur-uat-web/ur.log`
- UAT UR access: `/var/log/test-<region>-ur-uat-web/ur-access.log`

## Maintenance

Regenerate this field map rather than hand-editing it. Hand-maintained maps drift
silently, and the drift only surfaces as a wrong conclusion during an incident.

```spl
| metadata type=sourcetypes index=cfs_digital_ultimate_rewards_aws_89592
| fieldsummary maxvals=0
```

Run quarterly, diff against the committed version, and PR the delta. This also
catches the UAT-vs-prod extraction differences noted above.

Validate index availability using the base CLI `indexes` command.
