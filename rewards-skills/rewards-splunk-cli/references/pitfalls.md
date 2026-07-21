# Rewards Pitfalls Checklist

Run this checklist before finalizing findings — always. This is the step that
catches unit errors, repurposed fields, and incomplete-record traps.

Query construction rules live in `references/query-performance.md` and are applied
at step 4, before execution. This file is about interpreting what came back.

## Data Interpretation

- `responseMs` is in **microseconds**, not milliseconds.
  - ms = `responseMs / 1000`
  - seconds = `responseMs / 1000000`
  - Tomcat 10.1 changed `%D` semantics; verify units before comparing old and new logs.
  - Reporting it raw overstates latency by 1000× and has produced wrong severity calls.

- `restUri` in app logs has an `@` prefix.
  - Normalize before joining to access `urlPath`.

- `sm_userdn` is actually `X-Forwarded-Host` in current UR access logs.
  - The field was repurposed but not renamed in Splunk.
  - Do not use `sm_userdn` as a user identity field.

- `SM_CIGPROFILEID` and `SM_UNIVERSALID` carry the same value in UR access logs.
  - Use either as the user anchor, but do not treat them as independent identities.

- UAT field extraction may differ from production.
  - UAT fields are not always auto-mapped; confirm availability and use `rex` when needed.
  - UAT app logs may include `USER_SESSION` and `USER_DETAILS`; these do not
    necessarily exist in production.
  - A query that works in prod may silently return nothing in UAT.
  - See the field display map in `references/indexes/ur.md` before assuming raw field names.

- Some production access log records are incomplete because of a known ingestion bug.
  - A small percentage may be truncated or have missing or incorrect field values.
  - Cross-check with app logs when values look suspicious.
  - A missing access record does not prove the request was not served.

- ForgeRock field names are unverified.
  - If an FR query returns nothing, confirm the field names before concluding
    there was no auth activity. See `references/indexes/forgerock.md`.

## Correlation

- Did the downstream search window account for timing skew?
  - See the timing table in `references/correlation/ur-forgerock.md`.
  - Same-window searches drop correlated events and read as "no downstream activity."

- Is the join key the right one for the direction of the pivot?
  - `profileId` ↔ `SM_CIGPROFILEID` for user.
  - `traceId` for request, and the only key into ForgeRock.

- Does a symptom in Failure Signatures already explain this?
  - Checking there is faster than broadening the search.

## Result Sanity

- Does the result count look plausible for the window and the endpoint's traffic?
  A suspiciously round number often means a truncated or capped result.

- Is latency pinned at a round value across failures? That is a timeout, not
  slowness — identify which layer owns that value.

- Did any query use `transaction`? If so, the result may be silently truncated.
  Re-run with `stats` before trusting it.

## Before Reporting

- Was the noise catalog applied for every domain in scope?
  - `references/noise/ur.md` and `references/noise/forgerock.md`
  - Counts reported, not silently dropped.
  - Any entry past its `Review by` date not suppressed.
  - Any entry still `unverified` treated as advisory, not asserted as normal.

- Are all displayed field names display names, not raw Splunk names?
  - See the Field Display Map in `references/indexes/ur.md` and
    `references/indexes/forgerock.md`.

- Was `responseMs` converted before display?

- Was the SPL included in the response so it can be copied and run?

- Does any conclusion rest on a field flagged unreliable above? If so, say so in
  the response rather than presenting it as settled.
