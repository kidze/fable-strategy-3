# AUDIT2: strategies/xsection/final.py (round 2), 2026-12-26

Independent audit, research years only. Scripts: scratch/audit2_xsection/ (build.py, c1.py, c2.py, c3.py, cmpj.py).

**Verdict: the file is clean (checks 1 to 4 hold), but it is NOT a candidate: mark g fails.**

| check | result |
|---|---|
| 1. only allowed changes | yes. With the liquidity rule and tie rule switched off, all 13,602 x 7 weights equal primary's exactly (max difference 0.0). No setting differs. |
| 2. liquidity rule | respected. Own rule from raw 5-minute volume: 0 non-zero targets on a non-tradable coin. A coin about to be dropped is still held 4 h / 24 h before, so the rule is not read early or late. |
| 3. determinism | two fresh processes (different hash seeds) bit-identical; reversed coin order in the data also identical. |
| 4. longer history | look-ahead test passed (25 cuts, then 52 with another seed, max difference 0.0); also identical at all 9 liquidity switches since 2021, and 5 minutes either side. With 400 invented days added after the end, all old rows are unchanged. |
| 5. judge | rerun identical to the engineer's file. Marks abcdef pass, g fails. |

Own account replay (not lab.engine), scale 1: growth 0.3435, worst drop 0.1451 (in-bar 0.1512), Calmar 2.367, Sharpe 1.75.
- Mark b, own: double cost growth 0.2945, Calmar 1.848 (needs 1.18). Pass.
- Mark c, own: 15 minutes late growth 0.3386, keeps 0.986. Pass.
- Mark g, own: at x1.761 two orders are above 1% of the hour, both full exits from SOL forced by the liquidity rule:
  2023-06-04 00:05 (1.034%) and 2022-12-11 00:05 (1.010%). Fail. At scale 1.0 the largest is 0.61%, but the mark is judged at the official size.
- NEIGHBOURS: every step is 29% to 67% away; they cover all five settings. Not covered: the 4-hour clock. 10 of 10 grow, Calmar 1.86 to 2.99.

**Hindsight check.** Final is not better than primary from 2022: growth 0.215 against 0.274, Calmar 1.87 against 2.74, Sharpe 1.61 against 1.91.
The gap sits in the 133 days when SOL is out (log growth 0.024 against 0.219). On all other days they are equal (0.752 against 0.746).
The better full-window Calmar (2.37 against 1.82) comes only from before 2022.

**Weak points**
- The official size x1.761 (growth 0.649) rests on a halved worst drop in early 2021. One coin reaches 0.556 of the account and there is no squeeze guard.
- SOL volume here is spot volume, so on real perpetual volume the two failing orders might not occur. Not checked; it does not change the verdict.
- Two orders (XRP, DOGE, 2024-10-28 20:05) fill in an hour with zero recorded volume; the judge leaves them out of mark g.
- lab.tools.tradable counts the first, partial day (2019-09-08) as a full day: two coin-days differ from my rule in October 2019, outside the window.
- For up to a day after a switch the book is not exactly neutral (largest net 0.05 at scale 1, 0.14% of decisions). Follows from the rule.
- Not checked: the five-coin ("old majors only") figures and the walk-forward claim.
