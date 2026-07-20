# Rewards Pitfalls Checklist

Run this checklist before finalizing findings.

## Data Interpretation

- `responseMs` is in **microseconds**, not milliseconds.
  - ms = `responseMs / 1000`
  - seconds = `responseMs / 1000000`
  - Reporting it raw overstates latency by 1000× and has produced wrong severity calls.

- `restUri` in app logs has an `@` prefix.
  - Normalize before joining to access `urlPath`.

- UAT field extraction may differ from production.
  - Confirm field availability and use `rex` extraction when needed.
  - A query that works in prod may silently return nothing in UAT.

- `sm_userdn` field meaning can be repurposed.
  - Validate interpretation against current log conventions before using it as identity.

- Some production access log records are incomplete.
  - Cross-check with app logs when values look suspicious.
  - A missing access record does not prove the request wasn't served.

## Query Construction

- Always time-bound searches.
  - Broad unbounded queries skew troubleshooting and time out.
  - Prod default: `earliest=-1h`. Beyond 24h requires explicit confirmation.

- Check that filters are in the base search, not in `| where`.
  - `| where responseMs>5000000` scans every returned event.
  - `responseMs>5000000` in the base search filters at the index layer.

- Check that `| fields` appears immediately after the base search.
  - `| table` alone selects at display time and does not reduce the data moved
    between indexers and search head.

- Check for leading wildcards. `*foo` forces a full scan.

- If the query uses `transaction`, check whether `stats` would work instead.
  - `transaction` truncates silently under memory pressure. A partial result
    looks identical to a complete one.

## Correlation

- Did the downstream search window account for timing skew?
  - See the timing table in `references/correlation/ur-forgerock.md`.
  - Same-window searches drop correlated events and read as "no downstream activity".

- Is the join key the right one for the direction of the pivot?
  - `profileId` ↔ `SM_CIGPROFILEID` for user.
  - `traceId` for request, and the only key into ForgeRock.

## Before Reporting

- Was the noise catalog applied? (`references/noise/ur-forgerock.md`)
  - Counts reported, not silently dropped.
  - Any entry past its `Review by` date not suppressed.

- Are all displayed field names display names, not raw Splunk names?

- Was `responseMs` converted before display?

- Is the deeplink present, including on zero results?

- Does any conclusion rest on a field flagged unreliable above? If so, say so.
