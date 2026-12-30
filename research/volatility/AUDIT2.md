# Audit of volatility / final (round 2), 2026-12-26, research years only

Verdict: **candidate**. All seven marks pass and checks 1 to 4 hold. No unlisted change, no setting changed.
Scripts: scratch/audit2_volatility/ (build.py, a1.py to a4.py). Size 1.0 unless said.

## 1. Differences from primary.py (complete list)
- `tradable(ctx)` is read at the decision and an untradable coin gets 0 (closed list, 1).
- `depth` neighbours 0.75 / 1.25 instead of 0.85 / 1.15 (closed list, 2). Judge only; the old steps give Calmar 0.82 / 0.77.
- Name, description, comments. Window, hold, check, depth, both ladders, 50/50 split, start date and BTC on spot are the same.
- An untradable coin's slot stays in cash and the market average still uses all seven coins. This follows GUIDE's wording.

## 2. Liquidity rule
Own gate (5-minute dollars, full days, 30-day median, plain loop): 0 non-zero targets and 0 held coins while
untradable, over 45,966 decisions (the audited entry has 3,938 such coin-hours). Final's standing targets equal the audited ones
times my gate in every cell. Reading the gate one day later changes 92 cells, one day earlier 63: it is read at the decision.
My gate differs from the lab's on two days of October 2019 (partial first day of data), outside the window.

## 3. Determinism
Two fresh processes with different hash seeds: identical bytes. Coin order of the context shuffled: identical.

## 4. Longer history, look-ahead
Look-ahead PASS (25 cuts; again with 72 cuts, another seed; 44 cuts around the liquidity switches: 0 mismatches).
With 400 made-up days added after the data end, the research part is unchanged. The only fixed date is the start, 2020-09-28.

## 5. Numbers and marks
Judge re-run: identical to the engineer's file. Signals rewritten from raw 5-minute closes: 0 hours differ. Own
account code matches the engine's curve to 1e-14 (4,572 orders; no closing order lost on a dead bar).

| | own result |
|---|---|
| base | +30.6%, in-bar drop -43.2%, Calmar 0.77, Sharpe 1.13 |
| b, 2x cost (3x) | +28.0%, Calmar 0.70 (+25.4%, 0.63) |
| c, 15 / 30 / 60 min late | +33.6 / +31.4 / +26.4% (110 / 103 / 86% kept) |
| d, halves | Calmar 0.91 / 1.41 |
| e, years | 5 of 6 grow, +98% in total without 2021 |
| g, official size 0.56 | 100% under 1%, largest 0.20% |
| official size | +17.1%, from 2022 +10.8% |

f: 8 of 8 grow. Steps are real (a quarter to a half; `check_h` can only go up from 1 hour). Not exposed: the
ladders one by one and the market/coin split. I ran them: two other ladders and three single steps give Calmar 0.64 to 0.82,
split 0 to 100% gives 0.74 to 0.77, liquidity floor 50 / 200 / 300 million gives 0.84 / 0.72 / 0.77. No lucky point.
Weak side: a longer look-back. 36 hours: Calmar 0.51 (0.19 from 2022); 48 hours: 0.25, and a loss from 2022.

## 6. Hindsight on the change
From 2022: audited +19.0%, Calmar 0.72; final +18.8%, 0.71. Final is not better. The only differences are 279 SOL
hours while SOL was below the floor (2022-12 to 2023-10). From 2024 the books are the same.

## Weak points (not failures)
- 43 separate clusters, t 2.3; the best three are 58% of log growth. From 2022: 39 clusters, t 3.3, best three 44%.
- 2021 made +104%. At size 1.0 the in-bar drop is beyond the -35% budget; the official size is needed.
- Fills in a cascade are untested. The years were already looked at when the rule was chosen.
