# ForgeRock Query Starters

Execute through the base CLI:

```bash
python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py search '<SPL>'
```

All templates follow `references/query-performance.md`: filters in the base search,
`| fields` before transforms, `TERM()` for high-cardinality IDs, no leading wildcards,
no `tstats`, no `transaction`.

**These are written for prod.** They are correct in UAT too, just slower — UAT has
no indexed fields. Narrow the window before running against UAT.

Show the SPL in your response so it can be copied and run directly. Do not build
Splunk UI deeplinks. The base CLI resolves the environment and host.

**Timing note**: ForgeRock auth precedes the UR request. Always widen the window
backward when pivoting from UR access into ForgeRock. See the timing skew table in
`references/correlation/ur-forgerock.md`.

**Field names here are unverified** — see `references/indexes/forgerock.md`. If a
query returns nothing, confirm the field names before concluding there was no
auth activity.

---

## ForgeRock trace lookup

Window widened backward — FR auth precedes the UR request by up to ~10s.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  TERM(<TRACE_ID>) earliest=-1h latest=now
| fields _time, traceId, transactionId, result, message
| sort _time
```

---

## ForgeRock auth failures for a profileId

A single failure followed by a success is normal token refresh (FR-N-001).
Sustained failures without a success are a real session problem — see Failure
Signatures in the correlation map for that distinction.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  TERM(<PROFILE_ID>) result=FAILED earliest=-1h latest=now
| fields _time, traceId, transactionId, result, message
| sort _time
```

---

## ForgeRock auth failure rate over time

Use this to distinguish a spike from steady background failure volume before
treating failures as an incident.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  result=FAILED earliest=-1h latest=now
| fields _time, result
| timechart span=5m count
```

---

## ForgeRock auth outcome mix

Failure count alone is not meaningful without the success volume alongside it.

```spl
index=cfs_digauthciam_81712 sourcetype=cfs_digauthciam_ig_lob_aws*
  earliest=-1h latest=now
| fields _time, result
| timechart span=5m count by result
```
