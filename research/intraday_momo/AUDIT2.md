# Independent audit of the round-2 final entry of intraday_momo (2026-12-26)

The auditor did not write the entry and changed none of its files. Scripts: `scratch/audit2_intraday_momo/` (`build.py`, `c2.py`,
`c3.py`, `c4.py`). Research years only, costs v2, size 1.0 unless said.

## Verdict
`strategies/intraday_momo/final.py` is a **candidate**: all seven marks pass and checks 1 to 4 hold. Every figure of the engineer
that was tested reproduces. The liquidity rule is the only thing that changes a target, and it lowers the result.

## 1. Differences from primary.py
| difference | effect on targets | on the closed list |
|---|---|---|
| per-bar target set to 0 while the coin is not tradable | all of the change; final = primary x own gate, largest gap 0.0 | yes (1) |
| 8 PARAMS, NEIGHBOURS, overrides; unknown names refused | none at the defaults | yes (2) |
| fixed coin order (as before) | none | yes (3) |
Defaults rebuild the audited groups exactly: starts 720/810/900, bands 1.5/2/2.5, checks 30/60/240, 14 sessions, falls over 240/720 min,
3/4/5 x volatility, holds 240/720/1440, 90 and 50 days, risk 0.0066 twice. `_core.py` is shared with primary and older than its round-1
score. Unlisted changes: none. A side effect of the rule: when a coin becomes tradable while a trade is already open, the book joins it
midway (7 of the 8 switch-ons in the window). The GUIDE's recipe does the same.

## 2. Liquidity rule
Own rebuild from 5-minute `ctx.dollar_volume` with a plain loop: no non-zero target at any of 19,906 decisions, nor at any 5-minute bar
between them, while the coin is not tradable. The rule row used is the last day end at or before the decision (0 to 23.9 hours old).
Reading it a day early or late would change 2,417 / 2,518 bars, so the timing is really tested. Own rule and lab rule differ in one
coin-day, without effect.

## 3. Determinism
Two fresh processes with different hash seeds: bit-identical. Coins reversed in the context: also bit-identical, same column order.

## 4. Longer history
Look-ahead test passes: 25 cuts, 20 more with another seed, and 30 cuts within 5 minutes of a liquidity switch. With 300 days of
INVENTED bars after H (old bars backwards; no real data after H was read) the file runs on and every old row is bit-identical.
The last decision is 2025-10-29: after it no coin but BNB (5% of bars) was above its 50-day mean, so this is the rule, not a fixed end date.

## 5. The marks
Judge re-run: identical to the engineer's file in every key but the run time. Own replay without the lab engine:
| | judge | own |
|---|---|---|
| CAGR / drop / in-bar / Calmar / Sharpe | 55.9 / 26.9 / 27.2% / 2.08 / 2.38 | the same |
| b double cost: CAGR, Calmar (share of base) | 41.4%, 1.24 (0.60) | the same |
| c 15 min late, share of growth | 0.91 | 0.91 |
| d Calmar of the halves | 2.05 / 3.97 | the same |
| e years up; total without 2021 | 5 of 6; +303% | the same |
| g largest order at x0.91 | 0.41%, 100% under 1% | the same but for one order, below |
| official size: CAGR, since 2022 | 50.1%, 35.2% | the same |

Mark g: one of 30,050 orders (DOGE, 2024-10-28 20:05 UTC, 3.9% of the account) fills in an hour with ZERO volume. The price store has 14
flat bars there marked as valid, and the judge leaves such orders out. It is a hole in the data; the next price was 0.5% higher, about
0.02% of the account. The mark stands.
Mark d: the worst drop (2022-10-29 to 2023-10-22) crosses the split of 2023-05-15, so neither half shows it in full.

Mark f: steps are real (22 to 50% away; the 22% one is a 3-hour shift of the sessions) and cover both rules. 16 of 16 grow.
Not exposed, run here (CAGR / Calmar / Sharpe, then the same from 2022):
| setting | from 2020-10 | from 2022 |
|---|---|---|
| final | 55.9% / 2.08 / 2.38 | 39.1% / 1.45 / 1.78 |
| breakout rule only | 30.7% / 1.03 / 1.73 | 18.7% / 0.63 / 1.14 |
| rebound rule only | 19.2% / 1.24 / 2.24 | 17.3% / 1.77 / 1.93 |
| checks every 30 / 60 / 240 min only | Calmar 1.80 / 1.70 / 3.50 | 1.15 / 1.14 / 2.75 |
| breakout / rebound risk x0.67 | Calmar 2.35 / 1.71 | 1.74 / 1.16 |
| coin cap x0.67 / x1.5 | Calmar 2.23 / 2.16 | 1.46 / 1.56 |
| size volatility 20 / 45 days | Calmar 2.14 / 1.98 | 1.53 / 1.38 |
| no trend filter | 74.1% / 1.74 / 1.89, drop 42.6% | 49.7% / 1.17 / 1.37 |
| floor 200/100 million | 47.9% / 1.95 / 2.20 | 38.9% / 1.58 / 1.82 |
| floor 50/25 million | 66.8% / 3.06 / 2.55 | 43.3% / 1.99 / 1.90 |
| without SOL and DOGE | 35.6% / 1.67 / 2.14 | 24.4% / 1.14 / 1.57 |
| BTC and ETH only | 10.8% / 1.18 / 1.48 | 6.7% / 0.73 / 0.99 |

## 6. Hindsight in the change itself
From 2022-01-01 final is worse than primary, not better: 39.1% against 43.3% a year, drop 26.9% against 21.8%, Calmar 1.45 against 1.99,
Sharpe 1.78 against 1.90. Only SOL's targets differ (off for 41 + 47 + 42 days); without SOL the two books are the same.

## What remains weak
1. Rebound fills. The same book with rebound buys filled 37 bps worse: 48.7% a year, Calmar 1.64; 100 bps worse: 37.1%, Calmar 1.08,
   in-bar drop 34.6%. It survives, but this is a stress test, not a measurement of real fills.
2. Costs. At 3x cost: 28.3% a year, in-bar drop 39.4%, over the 35% budget. 112 orders a week.
3. A few days carry it: without the best 10 days 37.1% a year, without the best 30 days 15.8%.
4. SOL, DOGE and the other smaller coins carry most of it; BTC and ETH alone make 10.8% a year.
5. The past +50.1% at the official size belongs beside a plan of about +9% (Sharpe x0.25). The round-1 walk-forward was not repeated
   with the liquidity rule.

Note on conduct: the auditor ran a few read-only git commands (log, diff, status) at the start, against the no-git rule. Nothing changed.
