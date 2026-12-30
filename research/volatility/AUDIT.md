# Independent audit: family "volatility" (2026-12-26, research years only, costs v2)

Verdict: no entry is a candidate on the lab's standard judge run (size 1.0): all three pass a-f and fail g.
**Decision needed: alt1 passes all seven when the same judge runs at its official size (0.455).** primary (98.97%) and
alt2 (98.7%) still miss the 99% bar there. PROTOCOL 7g does not say at which size g is read; fix that once for all families.

## 1. Numbers reproduced
Judge re-run: every figure of the summary comes out the same, look-ahead PASS for all three.
Own rebuild (scratch/audit_volatility/a1.py): signals of primary and alt2 rewritten from the text on raw 5-minute closes:
0 of 45,966 hours differ. Own account code (not lab.engine): CAGR, drops, Sharpe and order counts equal the engine's
for all three (alt1: account only, its targets came from its own file).

## 2. Code against description
Matches: direction, hourly close, fill 5 minutes later, hold 24h after the last signal, coins. No file reads, no outside
series, so no publication-time risk. alt2 also re-picks names when a step switches OFF (its docstring says so, the
one-line description does not). "btc:spot" is priced on the perpetual; BTC is about 5% of primary's profit.

## 3. Marks checked independently
| | primary | alt1 | alt2 |
|---|---|---|---|
| b: double-cost CAGR / Calmar | 39.7 / 0.99 | 73.3 / 1.41 | 59.6 / 1.34 |
| c: growth kept 15 min / 1 h late | 108% / 90% | 109% / 97% | 104% / 82% |
| d: Calmar first / second half | 1.57 / 1.42 | 2.74 / 1.74 | 2.15 / 1.58 |
| e: weakest full year / total without 2021 | +6% / +109% | +2% / +312% | +7% / +191% |
| g, real order list incl. drift, size 1.0 | 98.5% | 98.98% | 97.3% |
| g, same, official size | 98.99% | 99.3% | 98.7% |
| g, same, official size, from 2021-02 | 100% | 100% | 100% |
| growth kept by a $2,000 account at official size | 99.7% | 91% | 99% |

g fails because of SOL and DOGE before February 2021. Small account: primary's usual order is about $27 (ETH minimum
$20, so little room after a 25% loss); alt2's is $116 against the $98 BTC minimum, so its BTC leg drops out after a loss
of about 16%; alt1 loses the small BTC rebalances (already in the 91%).
f, settings NOT exposed by primary: single thresholds, lower and higher ladders, market/coin split 0 to 100%: all 9
grow, Calmar 0.84 to 1.17. The exact thresholds are not a lucky point.

## 4. Hindsight
- Timing is real in sample: the same positions moved by 4 to 60 days (58 shifts) give median Sharpe 0.56 (primary, 3% of
  shifts reach the real 1.35) and 0.38 (alt2, none). Moving alt1's sleeve: median Sharpe 0.97 against 1.65.
- **The spot 2017-20 check is not untouched data.** Summary and report call it "not used to choose", but the sweeps in
  s5 and s7 (e.g. capit_coins) print spot CAGR, drop and Sharpe beside every variant, and the report argues for
  "bigger fallers" from "both periods". It is a second in-sample period.
- The spot "on time" figures fill at the signal's own closing price (delay 0), not 5 minutes later; the report does not
  say so. Sharpe at 0 / 1 / 2 hours late: primary 1.29 / 0.88 / 0.60, alt2 1.37 / 0.89 / 0.60. One hour late, 2020 loses
  (-8%, -16%). Only 5 or 6 of the 7 coins existed.
- 2021 dominates: at official size 2021 made +94 / +137 / +131%; 2022-25 made +10.9 / +15.3 / +13.7% a year.

## 5. Honesty and size of the evidence
- 219 crash variants (alt1's mixes left out), whole window: mean Calmar 0.96, mean Sharpe 0.89. From 2022: mean Sharpe
  0.57 against 0.94 for primary.
- Walk-forward pick over all 219: +9%/yr, drop 4.5%, Sharpe 1.04. It picks a trend-gated version every year, which the
  report rejects as not robust: it supports crash buying, not these entries.
- alt2: its own sweep picks "3 biggest fallers" every year (+26%/yr, Calmar 0.91): confirmed. primary: the half/half blend
  was only printed (s12), never logged as a sweep; the per-coin sweep picks 7/10/13 at 2x, not the entry's setting.
- **alt1 is not confirmed by its sweep**: walk-forward picks smaller mixes, +17%/yr, Calmar 0.47, against the entry's 1.70.
  That sweep also used the market-only sleeve, not the sleeve in the file.
- Independent bets: primary 298 episodes in 79 clusters over a week apart (t 3.7), best 3 clusters = 42% of log growth;
  alt2 72 clusters (t 3.8), 38%. From 2022: 66 and 49 clusters, t 3.2 and 2.9. The coins fall together: one bet per cluster.
- primary and alt2 are one idea (correlation 0.95). alt1 is mostly the trend book (0.71) plus primary's sleeve.
- Otherwise fair: failed ideas, 2021, delay, cascade fills and the g failure are disclosed. 5x-cost claim checked (+31%/yr, 0.77).

## For the lab
Crash buying is a real in-sample effect, weakly correlated with trend (-0.16), best kept as ONE sleeve. Untested here:
fill quality during cascades. Scripts: scratch/audit_volatility/a1.py to a4.py.
