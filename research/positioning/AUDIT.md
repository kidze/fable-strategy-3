# AUDIT: family positioning (2026-12-26)

Independent audit, research years only. Scripts: scratch/audit_positioning/ (common.py, c1.py .. c5.py).
"Size 1" = weights as written; "official" = the size with a 25% worst in-bar drop.

**Verdict.** final.py: clean code, all seven marks pass, checks 3 and 4 hold: CANDIDATE, planned at factor 0.25 (about
+8%/yr), not the report's 0.45 (+17.9%). alt1.py: passes the marks too, but its blind evidence is negative; do not use it.

| check | final | alt1 |
|---|---|---|
| judge rerun | identical in every field, marks abcdefg | identical, marks abcdefg |
| look-ahead test | passed | passed |
| own account (not lab.engine), size 1: growth / drop / Calmar / Sharpe | +41.1 / -19.9 / 2.07 / 1.74 | +25.7 / -22.4 / 1.14 / 1.21 |
| own double cost (mark b) | +34.7, Calmar 1.57 | +20.8, Calmar 0.88 |
| own 15 min late (mark c); 24 h late | +41.3; +34.5 (Sharpe 1.52) | +25.2; +14.9 (Sharpe 0.79) |
| own halves, Calmar (mark d) | 1.24 / 3.25 | 1.65 / 1.20 |
| own order size (mark g), largest since 2022 | 0.91% (ADA, 2022-12-25 01:05): fails at 1.10x the official size | 0.62% |
| own liquidity rule: targets on a coin not tradable | 0 | 0 |
| two processes, other hash seed; coins reversed | bit-identical; difference 0.0 | same |
| outside series used at publication time | yes (ctx.ext, day ends 01:00, last row used is the 23:00 hour) | yes |
| NEIGHBOURS | real steps on every setting that matters, 8 of 8 grow, middle Calmar 2.06 | real, 10 of 10 grow, 1.10 |

Not wide entries: the seven majors only. There is NO figure on coins outside the lab's nine.

## final.py: what holds
- The effect is broad. All 15 single smoothing x window cells grow (Sharpe 1.12 to 2.11); the entry (1.74) is the middle, not the top.
- Blind walk-forward, one winner at a time over all 276 crowd-ratio variants: Sharpe 1.68 (2024-25), always a fade. Letting it
  pick from 2023: 1.41. With the price twins in the pool: still 1.68. Over all 996 first-stage variants from 2022: 1.26.
  The average first-stage variant has Sharpe -0.22 (both directions were run, so about zero is expected).
- Against six price-momentum books of the same form: alpha t 2.84 (R2 0.40).

## final.py: what the report gets wrong or leaves out
1. **First position is 2022-06-26, not "spring 2022".** The blanked stretch (2022-02-18 to 05-09) plus the 180-day window keep
   the book flat for the first 176 days of its window. It therefore sits out the May and June 2022 crashes. Real history: 3.5 years.
2. **The size rests on that blanking, and the report does not test it.** With the flagged rows left in, the book trades from March
   2022 and loses 3, 8 and 10% in March, April, May: worst in-bar drop 26.4% instead of 21.3%, official size x0.93 instead of
   x1.19, growth +36%/yr instead of +50%. Blanking is the lab's instruction and may be right (bad data), but the pack audit
   could not confirm that the figures were bad, and a bot running then would not have known. If the flag is applied but whichever
   windows are ready are used, the result is better (+59%, Sharpe 1.92), so the logic itself is not hiding a loss there.
3. **Weak evidence in the first half.** Alpha beyond momentum: t 1.4 in 2022-23, 2.6 in 2024-25. Most of the proof is two years.
4. **Two coins carry half.** XRP and ADA made 48% of the profit. Without both: +18.7%/yr, Sharpe 0.86. Without XRP alone Sharpe is
   1.22 for the entry as filed; the report's "1.58 to 1.94" is for the one-day version, which it says.
5. **The short side alone loses** (-8.6%/yr, Sharpe -0.17; long side +43.8%). Expected for a hedge leg while prices rose, not in the report.
6. **Squeeze.** Largest target at official size 0.297 (any coin, long or short), 0.37 short / 0.46 long after drift. A doubling of the
   largest short costs about 30%. This is not theoretical: XRP rose 106% inside a day on 2023-07-13 while the book was short only
   about 0.13, and that cost 13.9% at the bar high (9% at hourly closes, the worst single-coin day).
7. Correlation with xsection from 2022-06-27 is 0.44 (report 0.35), carry_funding 0.36 (report 0.27). Still under 0.7.

## Chosen here, or published?
Fading the retail long/short ratio is an old idea, but this form is the lab's own: per-coin z-score, coin against coin, all-account
instead of top-trader ratio, seven coins, three daily books. All were settled after seeing the sweeps on the full window (the
3-day hold after a mark failed, disclosed, and it lowers the score). PROTOCOL Additions 07:33 item 7 gives 0.25 to everything but
trend_slow and carry_funding. Plan at 0.25: Sharpe 0.43, about +8%/yr. The walk-forward side is far higher and does not bind.
Independent bets: one effect, seven correlated coins, 43 months (67% positive), raw t 3.5 before any correction for search.
Without its three best months Sharpe is 1.31.

## alt1.py
- Its walk-forward of 1.09 comes from an ensemble sweep built after the parts were seen (flattered). One winner at a time over the
  180 blind taker and premium variants gives Sharpe -0.65 and -15%/yr.
- Each half alone is poor: taker 0.42 (drop 43%), premium 0.63 (drop 54%). Only the blend looks good, and 50/50 is the best mix tried.
- The decision hour matters: Sharpe 0.87 at 09:00 to 1.36 at 17:00. One day late: 0.79. The long side makes everything.
- The report discloses most of this and stakes nothing on it. The -0.65 is not in the report.

## Honesty of the report
Good on the whole: numbers reproduce, twins and losers are shown, the changed hold and the stress figure are disclosed. The ledger
holds 77 sweeps and 2,088 variants (report: 75 and about 2,050). Corrections needed: points 1, 2, 4 and the factor 0.45.
The two owner claims (raw level = short position; top traders add nothing) were tested fairly; I did not recompute them.
Nine-coin check redone: Sharpe 1.90 from 2025-03-23 (report 2.00); HYPE lost 1.6% and FARTCOIN made 5.3%: no evidence either way.

## Decisive next step
Run the rule unchanged on other coins' ratios from the same archive. Until then the evidence is seven of today's survivors.
