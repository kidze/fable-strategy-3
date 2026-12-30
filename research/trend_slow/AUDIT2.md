# AUDIT 2 of trend_slow: `final.py` (independent, 2026-12-26)

Research years only. Scripts: `scratch/audit2_trend_slow/` (build.py, a1.py = own rule, gate and account; a2.py).

## Verdict: candidate. All seven marks pass and checks 1 to 4 hold.

| | audited `primary` | `final` |
|---|---|---|
| growth / worst drop in bar / Calmar / Sharpe | +51.8% / -24.0% / 2.16 / 1.93 | +36.5% / -24.0% / 1.52 / 1.62 |
| 2022-01-01 on | +18.9%, Calmar 0.79, Sharpe 1.03 | +16.8%, 0.70, 0.94 |
| official size | not re-run | x1.04: +37.9%, since 2022 +17.3% |

1. **Differences.** Only the liquidity rule and the rounding of two comparisons change behaviour. My own rule code
   without them equals `primary` exactly; with them it equals `final` exactly (same no-order pattern, difference 0.0).
   PARAMS, NEIGHBOURS and the first date are identical. Neither file changed after the first audit's base was scored.
   The trend-question rounding changes no answer since 2020-09. The band rounding settles 77 exact ties in `primary`.
2. **Liquidity.** Own gate from `ctx.dollar_volume("1d")`: 0 targets, explicit or standing, on a closed gate.
   (`primary` has 188 explicit ones.) The gate is read at the decision, 5 minutes after the day end it uses: shifting
   my gate a day either way creates violations. The one SOL order on a closed gate is the closing sale of 2023-06-04.
3. **Determinism.** Two fresh processes with different hash seeds: identical bytes. Reversed coin order in the file and
   shuffled coin order in the context: identical weights.
4. **Longer history.** No end date, last-row or whole-sample statistic; the only date is the start, 2020-09-23. Look-ahead
   test: the judge's passes, and mine with 72 cuts at zero tolerance passes. The price pack's manifest shows all seven
   coins reaching 2026-12-26 (dates only were read).
5. **Marks.** Judge re-run: file identical to the engineer's. Marks b, c, d, e and the order-size part of g recomputed
   with an own account: double cost +35.5%, Calmar 1.45; 15 minutes late +36.4%; halves 2.35 / 1.27; 4 of 6 years up,
   +20.2% without 2021; 2,375 orders, largest 0.45% of the hour. All agree. Neighbours are real steps (22% to 100%) on
   all five live settings; only the switched-off BTC gate is not moved. 10 of 10 grow, middle Calmar 1.52.
6. **Hindsight.** `final` is worse than `primary` since 2022, not better: -1.8 points a year, all of it 2023 (SOL's gate
   closed three times). Nothing to explain away.

## Weak points (not failures)
- Two of the last four years lost. Sharpe since 2022 is 0.93 at the official size, against 1.61 for the whole window.
- Mark e passes at 4 of 6 years, and one of the four is the 91-day stub of 2020. Without it: 3 of 5, exactly the 60% bar.
- The coin list is still chosen knowing which coins lasted; the gate removes early entry, not that choice.
- Plan about +14% a year. The +19.7% walk-forward figure was made without the liquidity rule, so it is not like for like.
- `final.py` still imports SPEEDS from `_common.py`: freeze both files.
