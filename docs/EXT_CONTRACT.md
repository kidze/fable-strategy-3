# Outside-data contract (every pack under `data/ext/`)

The lab's rule: **a strategy may only use a value from the moment it could really have been known.**
Every outside series therefore carries its own availability time, and the lab cuts on it.

## Files

- `data/ext/<pack>/<series>.parquet` — one file per series (a "series" may have several value columns).
- `data/ext/<pack>/MANIFEST.json` — one entry per series (see below).
- `scripts/ext/<pack>.py` — the downloader. Re-runnable, idempotent, resumable. Running it again
  refreshes every file of the pack to "now". No keys, no logins, public endpoints only.

## Parquet schema (strict)

| column | type | meaning |
|---|---|---|
| `ts` | datetime64[ns, UTC] | the period the value describes (daily data: that day at 00:00 UTC; weekly: the reference day; intraday: the START of the bar) |
| `available_at` | datetime64[ns, UTC] | the earliest moment a trader could have had THIS value. Conservative. Never earlier than the real publication. |
| value columns | float64 | named in snake_case |

- Sorted by `ts`, unique `ts`, no all-NaN rows.
- `available_at` must be strictly later than the end of the period the value describes.
- If the source revises old values (M2, CPI, on-chain figures, back-filled supply data), either
  (a) store the FIRST-PRINT / vintage value, or (b) mark the series `"revisable": true` in the manifest
  and say how large the revisions are. Never silently store today's revised history with an early `available_at`.

## MANIFEST.json entry

```json
"<series>": {
  "file": "<series>.parquet",
  "description": "...",
  "source_url": "...",
  "unit": "...",
  "freq": "1d | 1w | 1h | 8h | event",
  "availability_rule": "how available_at was set and why (publication schedule + safety margin)",
  "revisable": false,
  "revision_note": "",
  "first_ts": "...", "last_ts": "...", "rows": 0,
  "fetched_at": "UTC timestamp of the download"
}
```

## Politeness and safety

- At most 4 requests a second to any host, retries with back-off, and STOP for good on HTTP 418 or 429
  from Binance (a ban grows if you keep asking).
- Read-only access to other projects' folders. Never write, move or delete outside `C:\fable-strategy-3`.
