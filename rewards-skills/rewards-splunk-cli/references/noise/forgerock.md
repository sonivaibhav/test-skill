# ForgeRock Known Noise

Catalog of ForgeRock errors that appear continuously in healthy operation.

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
| FR-N-001 | Single 401 followed by successful retry | `cfs_digauthciam_ig_lob_aws*` | TBD | 401 sustained for the same profileId without a success | identity-platform | 2026-07-19 | 2027-01-19 | unverified |

### Reasons

- **FR-N-001** — Normal token refresh cycle. The retry succeeding is the tell. A
  401 with no subsequent success for the same profileId is a real session problem,
  not noise — see Failure Signatures in the correlation map for that distinction.

## Filling In Baselines

Every entry needs a measured baseline before it is trusted for suppression. Until
`Status` is `verified`, treat suppression as advisory.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  result=FAILED earliest=-7d latest=now
| timechart span=1h count
| stats avg(count) as avg_per_hr, max(count) as peak_per_hr, stdev(count) as stdev
```

Set `Escalate if` at roughly `avg + 3×stdev` for steady distributions, or 5×
baseline where the distribution is spiky. Record the actual number, then flip
`Status` to `verified`. See `references/noise/ur.md` for a worked example.

Note: `result` and its values are unverified — see the field map caveat in
`references/indexes/forgerock.md`. Confirm the field exists before trusting a
zero result from this query.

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
Note: FR-N-001 suppression expired 2027-01-19 and was not applied.
12 events reported in Findings.
```
