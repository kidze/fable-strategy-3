# Independent audit of events (2026-12-26)

The auditor did not write the family; no file of it was changed. Scripts: `scratch/audit_events/` (`a1.py` own account
replay without lab.engine, own calendars; `a2.py` event tables; `a3.py` search-adjusted placebo; `a4.py`, `a6.py` probes).
Research years only, costs v2.

## Verdict
All three entries reproduce exactly, do what their text says, and pass marks a to g. alt2 contains primary (daily
correlation 0.83): one idea, one finalist slot. By the protocol's ranking (weaker-half Calmar) that is **alt2**. The part
with real evidence is the FOMC reaction (primary); the expiry short is weak and the pre-FOMC long is unproven.
Plan with +5%/yr (primary) and at most +9%/yr (alt2) at official size, not +25% and +60%.

## Marks (size 1; own replay equals the engine: 18.3 / 4.9 / 32.9 %/yr)
| | primary | alt1 | alt2 |
|---|---|---|---|
| CAGR / drop / in-bar drop | 18.3 / 17.5 / 18.6% | 4.9 / 4.4 / 4.6% | 32.9 / 12.9 / 14.1% |
| Calmar / Sharpe | 1.05 / 1.35 | 1.12 / 1.11 | 2.55 / 1.77 |
| a look-ahead | pass | pass | pass |
| b double cost: CAGR, Calmar (need half) | 17.3%, 0.96 | 3.5%, 0.62 (needs 0.56) | 27.4%, 1.97 |
| c 15 min late / 1 h late, share of growth | 103 / 95% | 88 / 43% | 100 / 83% |
| d Calmar half 1 / half 2 | 1.07 / 1.91 | 1.40 / 1.32 | 2.86 / 3.20 |
| e years up; CAGR without best year | 6 of 6; 15.2% | 5 of 6; 3.2% | 5 of 6; 28.5% |
| f growing; middle Calmar | 4 of 4; 0.89 | 2 of 2; 0.570 (needs 0.560) | 8 of 8; 2.12 |
| g orders | pass | pass | pass |

Marks b, c, d, e were recomputed on the own replay: same figures. Mark g, $2,000 account at official size: smallest order
about $92 (primary), $116 (alt2), far larger for alt1. A $5 to $100 minimum changes growth by less than 0.1%.
alt1 passes b and f by a hair, and f rests on two neighbours (2 h: Calmar 0.31; 6 h: 0.83). With 3 and 5 hours added the
middle is 0.85. Moving its whole window one hour earlier or later gives 0.19 / 0.22.

## Code against text
- Release moments come from ctx.ext (known 1 minute later); first use is 10 to 15 minutes after. No leak.
- The hard-coded FOMC list equals the pack's 42 scheduled meetings. Dates only, public long in advance.
- alt2 sells the pre-statement long 10 minutes before the release. An order 15 minutes late holds it THROUGH the
  release. Not in the report.
- At official size alt2 asks for 3.62x in the expiry short; the cap cuts it to 3x.

## Hindsight and evidence
1. **FOMC reaction survives a fair search test.** The whole 40-cell search (4 first moves x 5 holds x 2 coin sets, both
   directions) repeated on 5,000 random calendars: best cell as strong in 0.4% of draws, about 1.2% after allowing for
   three release types. Picked on 2020-22 alone (30 min, 96 h, BTC+ETH), it made +350 bps per event after (t 2.5, gross).
2. **But it is 42 bets, unevenly spread.** Gross +236 bps per meeting, t 3.5, hit 67%. Five meetings give 47% of the sum.
   Without the best 3: 12.0%/yr, Calmar 0.69. Without the best 5: 8.6%, 0.49.
3. **First-move window is the fitted setting.** Calmar by window: 10 min 0.40, 15 0.55, 20 1.17, 30 1.26, 45 0.32, 60 0.34,
   90 0.02, 120 -0.02. The 60/120/240 blend, one more step up, has 0.13 to 0.21.
4. **Outside tests do not support it.** The untouched rule on the lab's 5-minute bars 2019-09 to 2020-09 (8 meetings, not
   used in the report): BTC -63 bps, t -0.9. On the FOMC minutes (three weeks later, 41 releases): 0.0%/yr, Sharpe 0.07.
5. **Expiry short.** 62 events, -54 bps, t -3.4, two thirds of months down. Over a grid of 186 four-hour windows around the
   expiry, a cell that strong appears by luck in about 7% of sign-flipped histories. In 2020-22 alone, two other cells were
   stronger. 2021 is the core (-115 bps); since 2023 the account makes 1.6%/yr. 2019-09 to 2020-09: -14 bps, t -0.6 (13).
6. **Pre-FOMC long**: +64 bps, t 1.8, against +30 for every Wednesday at that clock. Adds 2.8 points of growth to alt2.
7. **alt2** is hand-weighted (1 / 2 / 0.5) after the sleeves were seen; no reason is given for the weights. Single changes
   of weight keep Calmar 2.1 to 2.9. Moving everything at once (97 random mixes): 0.88 / 1.42 / 2.08 (10% / middle / 90%).

## Is the report honest?
Yes: numbers are right, weak points and the failed 2017-20 sample are stated, plans are low. Corrections:
- alt1 is the top cell of its sweep (1st of 24 on Calmar and Sharpe; median Calmar 0.37). Not said.
- Walk-forward: confirms the FOMC idea only partly (single windows 9.4%/yr, Calmar 0.34, 2025 -13%); the ensemble (16.8%,
  1.51) and event_book (25.2%, 2.21) sweeps were built around the windows already seen to work, and event_book holds the
  finished primary fixed, so they flatter. The expiry pick (2.0%, 0.40) and pre-FOMC pick (1.6%, 0.19) do not confirm.
- "Only the last Friday falls in both periods" holds for the 04-08 slot on other days. Across all slots, 12-16 UTC eleven
  days later also falls in both (t -2.0, -2.1).
- "Next test 1" (minutes) was already answered by its own +3 week shift: nothing.
