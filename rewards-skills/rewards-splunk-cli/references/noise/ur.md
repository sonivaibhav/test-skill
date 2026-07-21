# UR Known Noise

Catalog of UR errors that appear continuously in healthy operation.

Read this at step 6 of the investigation flow — always, even when results look clean.

## Suppression Rule

Suppress these from the **Summary** and **Findings** sections. Always report the
count in the **Suppressed** section. Never silently drop them.

Known noise that spikes is itself a signal. A suppression list that hides volume
is where a real incident goes unnoticed for an hour.

See `references/output-format.md` for the exact reporting format.

## Catalog

`Status` column: `verified` means the baseline was measured against this
environment. `unverified` means it was seeded from expected behavior and still
needs a real measurement before it is trusted for suppression.

| ID | Pattern | Sourcetype | Baseline | Escalate if | Owner | Added | Review by | Status |
|---|---|---|---|---|---|---|---|---|
| UR-N-001 | `ClientAbortException` / broken pipe | `cfs_ultimate_rewards_ur_st` | TBD | rate > 5× baseline, or correlates with a 5xx spike | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |
| UR-N-002 | Health check / probe requests on monitoring endpoints | `cfs_ultimate_rewards_ur_access_st` | TBD | probe failures appear (non-200) | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |
| UR-N-003 | Incomplete access log records (missing fields) | `cfs_ultimate_rewards_ur_access_st` | TBD | rate increases materially — suggests a logging regression | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |

### Reasons

- **UR-N-001** — Client disconnected before the response completed. Usually user
  navigation. Harmless in isolation; meaningful if it moves with 5xx volume.
- **UR-N-002** — Load balancer and k8s liveness probes. Constant volume by design.
  The probes succeeding is the normal state; failures are not noise.
- **UR-N-003** — Known ingestion bug, documented in pitfalls. A small percentage of
  records are truncated or carry missing values. Do not conclude a request failed
  because its access record is incomplete.

## Filling In Baselines

Every entry needs a measured baseline before it is trusted for suppression. Until
`Status` is `verified`, treat suppression as advisory and mention the count without
asserting it is normal.

Run against a known-healthy window and record the hourly rate:

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  "ClientAbortException" earliest=-7d latest=now
| timechart span=1h count
| stats avg(count) as avg_per_hr, max(count) as peak_per_hr, stdev(count) as stdev
```

### Worked example

Suppose that query returns `avg_per_hr=31.4`, `peak_per_hr=88`, `stdev=12.1`.

- Baseline → `~31/hr`
- Escalate if → `avg + 3×stdev` ≈ 68/hr. The observed peak of 88 exceeds that, so
  the distribution is spiky — round up to `> 100/hr` rather than alerting on a
  normal peak.
- Status → `verified`

The row becomes:

| ID | Pattern | Sourcetype | Baseline | Escalate if | Owner | Added | Review by | Status |
|---|---|---|---|---|---|---|---|---|
| UR-N-001 | `ClientAbortException` / broken pipe | `cfs_ultimate_rewards_ur_st` | ~31/hr | rate > 100/hr, or correlates with a 5xx spike | rewards-platform | 2026-07-19 | 2027-01-19 | verified |

Prefer `avg + 3×stdev` for steady distributions and 5× baseline where the
distribution is spiky. Record the actual number, not the formula.

## Adding an Entry

Every field is required. The three that get skipped and shouldn't:

- **Baseline** — without it, the skill cannot distinguish "normal noise" from
  "this noise just went up 20×", which is often the actual incident.
- **Escalate if** — noise that suddenly matters. This is the escape hatch that
  keeps suppression from being absolute.
- **Review by** — six months out. Stale suppressions accumulate and are how
  outages get missed. An expired entry stops being suppressed until someone
  re-confirms it.

## Expiry Behavior

If today's date is past an entry's `Review by`, do not suppress on it. Report the
events normally and flag it:

```
## Suppressed
Note: UR-N-001 suppression expired 2027-01-19 and was not applied.
35 events reported in Findings.
```
