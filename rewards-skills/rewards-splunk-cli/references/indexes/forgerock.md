# ForgeRock Index Presets

## Index

| Domain | Index | Notes |
|---|---|---|
| ForgeRock auth logs | `cfs_digauthciam_81712` | Authentication and identity trace correlation |

## Sourcetype Pattern

- `cfs_digauthciam_ig_lob_aws*`

## Field Display Map

Use the display name in all output. Use the raw name only inside SPL.

> **Status: unverified.** These field names have not been confirmed against a
> `fieldsummary` run on this index. Verify before relying on them — see Maintenance
> below. If a field turns out not to exist, correct this table rather than working
> around it in a query.

### ForgeRock auth logs (`cfs_digauthciam_ig_lob_aws*`)

| Raw field | Display name | Join key | Notes |
|---|---|---|---|
| `_time` | Time | | |
| `traceId` | Trace ID | yes | Join key from UR access logs — the only key into FR |
| `transactionId` | Transaction ID | | FR-internal transaction anchor |
| `result` | Auth Result | | e.g. `SUCCESSFUL`, `FAILED` |
| `message` | Message | | Human-readable auth event detail |

## Suppress From All Output

`_raw`, `punct`, `splunk_server`, `linecount`, `date_*`, `timestartpos`,
`index`, `sourcetype`, `source`, `host`, `eventtype`, `tag`

## Default Output Fields

- **ForgeRock:** `_time, traceId, transactionId, result, message`

## Timing

ForgeRock auth precedes the UR request. When pivoting from UR access into FR,
widen the window backward — see the timing table in
`references/correlation/ur-forgerock.md`. A same-window search will miss the
auth event and read as "no FR activity."

## Maintenance

Confirm the field map against the index before trusting it:

```spl
| metadata type=sourcetypes index=cfs_digauthciam_81712
| fieldsummary maxvals=0
```

Run quarterly to confirm field extraction is stable and catch sourcetype changes.
Once verified against a real run, remove the unverified note above.
