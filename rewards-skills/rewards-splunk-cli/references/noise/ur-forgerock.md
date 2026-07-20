# UR and ForgeRock Known Noise

Catalog of errors that appear continuously in healthy operation.

## Suppression Rule

Suppress these from the **Summary** and **Findings** sections. Always report the count
in the **Suppressed** section. Never silently drop them.

The reason for reporting counts rather than dropping outright: known noise that
spikes is itself a signal. A suppression list that hides volume is where a real
incident goes unnoticed for an hour.

Report format:

```
## Suppressed
47 known-noise events — UR-N-001 ×35 (within baseline), FR-N-001 ×12 (within baseline)
```

If any entry exceeds its `Escalate if` condition, do **not** suppress it. Promote it
into Findings and say why:

```
## Findings
UR-N-001 fired 380× against a ~30/hr baseline — above escalation threshold, not treated as noise.
```

## Catalog

Status column: `verified` means the baseline was measured against this environment.
`unverified` means it was seeded from expected behavior and still needs a real
measurement before it is trusted for suppression.

| ID | Pattern | Sourcetype | Baseline | Reason | Escalate if | Owner | Added | Review by | Status |
|---|---|---|---|---|---|---|---|---|---|
| UR-N-001 | `ClientAbortException` / broken pipe | `cfs_ultimate_rewards_ur_st` | TBD | Client disconnected before response completed. Usually user navigation. | rate > 5× baseline, or correlates with a 5xx spike | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |
| UR-N-002 | Health check / probe requests on monitoring endpoints | `cfs_ultimate_rewards_ur_access_st` | TBD | Load balancer and k8s liveness probes. Constant volume by design. | probe failures appear (non-200) | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |
| UR-N-003 | Incomplete access log records (missing fields) | `cfs_ultimate_rewards_ur_access_st` | TBD | Known logging gap. Documented in pitfalls. | rate increases materially — suggests a logging regression | rewards-platform | 2026-07-19 | 2027-01-19 | unverified |
| FR-N-001 | Single 401 followed by successful retry | `cfs_digauthciam_ig_lob_aws*` | TBD | Normal token refresh cycle. The retry succeeding is the tell. | 401 sustained for the same profileId without a success | identity-platform | 2026-07-19 | 2027-01-19 | unverified |

## Filling In Baselines

Every entry needs a measured baseline before it should be trusted for suppression.
Run this against a known-healthy window and record the hourly rate:

```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_st
  "ClientAbortException" earliest=-7d latest=now
| timechart span=1h count
| stats avg(count) as avg_per_hr, max(count) as peak_per_hr, stdev(count) as stdev
```

Set `Escalate if` at roughly `avg + 3×stdev`, or 5× baseline where the distribution
is spiky. Record the actual number, then flip Status to `verified`.

## Adding an Entry

Every field is required. The three that get skipped and shouldn't:

- **Baseline** — without it, the skill can't distinguish "normal noise" from
  "this noise just went up 20×", which is often the actual incident.
- **Escalate if** — noise that suddenly matters. This is the escape hatch that keeps
  suppression from being absolute.
- **Review by** — six months out. Stale suppressions accumulate and are how outages
  get missed. An expired entry stops being suppressed until someone re-confirms it.

## Expiry Behavior

If today's date is past an entry's `Review by`, do not suppress on it. Report it
normally and flag it:

```
## Suppressed
Note: UR-N-001 suppression expired 2027-01-19 and was not applied. 35 events reported in Findings.
```
