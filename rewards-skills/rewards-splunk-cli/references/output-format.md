# Output Format

How to render investigation results. This file is meant to be tweaked per team —
change the sections or the tone here without touching the skill's logic.

The person reading this output is usually triaging under time pressure. They want
to know what happened and what to do next, not what the raw Splunk field names were.

## Structure

Use this order. Omit a section only where noted.

```
## Summary
Two or three plain sentences. What happened, where, how bad, and whether it is
still happening. No SPL, no raw field names, no index names.

## Findings
Table using display names from the index reference for the domain.
Profile ID, not profileId. Latency (s), not responseMs.

## Suppressed
N known-noise events — ID ×count (within baseline).
Omit this section only when the count is zero.

## Query
The SPL that produced these results, in a code block, ready to copy and run.

## Next Step
One line when a clear next query or action follows from the findings.
Omit when the investigation is complete.
```

## Display Rules

**Use display names everywhere in Summary and Findings.** The mapping lives in
`references/indexes/ur.md` and `references/indexes/forgerock.md`. Raw field names
belong inside SPL only. If a field is not in the display map, either add it to the
map or leave it out of the output — do not invent a label.

**Never surface these fields**, in any section:

`_raw`, `punct`, `splunk_server`, `linecount`, `date_*`, `timestartpos`,
`index`, `sourcetype`, `source`, `host`, `eventtype`, `tag`

**Always convert `responseMs` before display.** It is microseconds, not milliseconds.
Divide by 1,000,000 for seconds. Reporting it raw overstates latency by 1000× and
has produced wrong severity calls.

**Round latency to 3 decimal places.** More precision than that is noise.

**Timestamps in the user's local time**, with the timezone stated once.

## Suppression Reporting

Report the count. Never silently drop.

```
## Suppressed
47 known-noise events — UR-N-001 ×35 (within baseline), UR-N-002 ×12 (within baseline)
```

When an entry exceeds its `Escalate if` condition, it is not noise for this
investigation. Promote it into Findings and say why:

```
## Findings
UR-N-001 fired 380× against a ~30/hr baseline — above escalation threshold,
not treated as noise.
```

When an entry is past its `Review by` date, do not suppress it. Report the events
normally and flag the expiry:

```
## Suppressed
Note: UR-N-001 suppression expired 2027-01-19 and was not applied.
35 events reported in Findings.
```

## Query Section

Show the SPL. It is how the person verifies the result and adapts the query
themselves. Do not construct Splunk UI deeplinks.

Show the query as it was actually run, including the time bounds. A query shown
without `earliest` and `latest` cannot be reproduced.

## Confidence and Caveats

If a finding rests on a field flagged unreliable in `references/pitfalls.md`,
say so in one clause rather than presenting it as settled:

> Three requests show no matching access record. Access logging has a known
> ingestion gap, so this does not confirm the requests failed.

Do not pad the response with generic caveats. One specific caveat is useful;
a paragraph of hedging is not.

## Zero Results

A search that returns nothing is a finding, not an error. Say what was searched,
over what window, and what the most likely explanations are — wrong time window,
wrong index, field not extracted in this environment, or the events genuinely do
not exist. Show the SPL so the person can adjust it.

## Example

````
## Summary
Checkout endpoint returned 502s for roughly eight minutes starting 14:22 ET,
affecting 47 requests across two pods. Errors stopped without intervention and
the endpoint has been clean for the last 30 minutes.

## Findings
| Time | Endpoint | HTTP Status | Latency (s) | Pod |
|---|---|---|---|---|
| 14:22:07 | /rewards/checkout | 502 | 30.004 | ur1-web-7d9f |
| 14:22:11 | /rewards/checkout | 502 | 30.001 | ur1-web-4b2c |

Latency pinned at 30s on every failure, which matches a downstream timeout
rather than an application error.

## Suppressed
12 known-noise events — UR-N-001 ×12 (within baseline)

## Query
```spl
index=cfs_digital_ultimate_rewards_aws_89592 sourcetype=cfs_ultimate_rewards_ur_access_st
  httpCode=502 earliest=-1h latest=now
| fields _time, urlPath, httpCode, responseMs, podName, traceId
| eval responseSeconds=round(responseMs/1000000, 3)
| fields - responseMs
| sort - _time
```

## Next Step
Pivot one of these traceIds into ForgeRock to rule out an auth-side timeout.
````
