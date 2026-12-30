# intraday_momo: day-trading rules (research years only, to 2025-12-26 05:05 UTC)

Find window 2020-10-01..2022-12-31, confirm 2023-01-01..2025-12-25. Majors, perpetuals, 5 bps fee +
slippage per fill, real funding, fill at the open 5 minutes after the decision.
About 1,750 variants logged in results/ledger.jsonl; tables in research/intraday_momo/sweeps/.

## Ideas in the order tried (median / average / best over the sweep, engine, sweep sizing)
| idea | variants | avg CAGR | med Calmar | best Calmar | walk-fwd 2022+ CAGR / Calmar | verdict |
|---|---|---|---|---|---|---|
| session momentum (first F min -> rest of day) | 72 | -31% | -0.33 | 1.03 | +4% / 0.07 | dead after 2023 |
| first F min -> last part of day | 72 | -38% | -0.42 | 0.68 | -8% / -0.21 | nothing |
| noise-area band breakout, both sides | 90 | -24% | -0.25 | 0.79 | -2% / -0.04 | short side kills it |
| opening-range breakout | 72 | -66% | -0.67 | -0.36 | -76% / -0.76 | nothing |
| intraday Donchian + trailing stop + day-end exit | 24 | -21% | -0.28 | 0.12 | -10% / -0.17 | nothing |
| sell after a squeeze (short) | 64 | -61% | -0.67 | -0.18 | -20% / -0.33 | strongly negative |
| buy after a sharp fall | 64 + 72 (volume, stop) | +26% | 0.42 | 1.44 | +15% / 0.89 | holds |
| rebound: 13 filters, confirmation, vol window, trend x window | 540 | +20..35% | 0.45-0.95 | 2.21 | +4..24% | trend filter halves the drop |
| momentum filters (trend, volume, long, short) | 182 | +6..12% | 0.07-0.26 | 2.25 | +2..3% | only long side works |
| LONG-only breakout, session start swept 0..1200 | 99 (no filter) / 99 (trend) | +63 / +65% | 1.21 / 1.72 | 3.48 | +44% / 2.04, +29% / 1.19 | holds |
| final rules, one setting changed at a time | 8 + 10 | +72 / +35% | 2.00 / 1.32 | 2.25 | +29% / 0.86, +25% / 1.18 | all positive |
Not helpful: buying only after the price turned up (confirm 5-60 min), 7-day volatility, volume-spike filter, stops.

## Per trade, rejected families (median variant; bps gross / net / net with orders 15 min late)
| family | find n | find | confirm n | confirm | top-5% share of profit (find) |
|---|---|---|---|---|---|
| session momentum | 2,347 | 24 / 10 / 9 | 2,911 | 1 / -13 / -13 | 3.1x |
| late-day momentum | 2,999 | 4 / -9 / -12 | 4,160 | 0 / -13 / -14 | 3.4x |
| noise band both sides | 4,007 | 31 / 16 / 17 | 5,242 | 2 / -12 / -11 | 4.1x |
| opening range | 6,097 | 12 / -2 / -3 | 8,090 | 0 / -13 / -13 | 16x |
| Donchian | 1,798 | 11 / -4 / -6 | 2,372 | -1 / -14 / -23 | 5.3x |
| fade a squeeze | 1,524 | -51 / -64 / -62 | 1,950 | -34 / -47 / -45 | - |
| buy a fall | 1,395 | 76 / 63 / 55 | 1,916 | 41 / 26 / 26 | 1.3x |

## The two rules kept (both only for a coin whose last full UTC day closed above its 50-day mean)
A "breakout": sessions from 12:00, 13:30, 15:00 UTC; buy when the close is above session open x
(1 + m x usual move at that time of day, 14 sessions), m 1.5/2/2.5, checked every 30/60/240 min; sell at
session end. B "rebound": buy when the 4h or 12h return is below -m x 90-day volatility (m 3/4/5); hold 4/12/24h.

| per member-trade | n | coin-days | gross | net | median | win | top-5% share | net 15 / 60 min late | hours |
|---|---|---|---|---|---|---|---|---|---|
| A find | 21,633 | 1,816 | +179 | +158 | +28 | 53% | 1.01x | +160 / +152 | 17.6 |
| A confirm | 30,062 | 2,656 | +56 | +40 | -17 | 47% | 1.53x | +41 / +38 | 17.3 |
| B find | 2,955 | 372 | +280 | +266 | +153 | 63% | 0.60x | +238 / +111 | 12.4 |
| B confirm | 4,547 | 673 | +167 | +151 | +86 | 65% | 0.56x | +104 / +82 | 12.7 |
Members overlap heavily: coin-days, not member-trades, is the honest sample size.
Control for A: buying at the same minute of the session in any up-trend day makes +58..69 bps (find) and
+22..28 bps (confirm) gross; the breakout days make +128..238 and +39..90. So part of A is just being
long in an up-trend; the breakout adds 15-60 bps after 2023.

## Entries (2020-10-01..2025-12-25; in-bar drop set to about 25%)
| entry | run | CAGR | worst drop (in-bar) | Calmar | Sharpe |
|---|---|---|---|---|---|
| primary A+B | base | +77.3% | -21.8 (-24.9) | 3.55 | 2.66 |
| | double cost | +59.7% | -27.7 (-27.8) | 2.16 | 2.21 |
| | 1 hour late | +59.1% | -20.8 (-20.9) | 2.84 | 2.20 |
| alt1 = A | base | +47.7% | -25.6 (-25.6) | 1.87 | 2.04 |
| | double cost | +34.9% | -31.5 (-31.6) | 1.11 | 1.60 |
| | 1 hour late | +48.0% | -23.2 (-23.2) | 2.07 | 2.03 |
| alt2 = B | base | +33.6% | -21.8 (-25.2) | 1.54 | 2.46 |
| | double cost | +30.0% | -22.0 (-25.4) | 1.36 | 2.26 |
| | 1 hour late | +15.2% | -17.5 (-19.9) | 0.87 | 1.45 |
By year (2020 from Oct): primary +31 +265 -2 +42 +144 +24; A +25 +170 -1 +21 +73 +10; B +9 +68 -1 +27 +70 +17.
15 minutes late: primary +70.0% (Calmar 3.33), A +48.9% (2.19), B +24.7% (1.29). All pass the look-ahead test.
Halves: primary Calmar 3.99 / 4.27; A 2.75 / 2.44; B 1.26 / 2.87. Daily correlation A vs B 0.22.
Size for a 20% / 35% drop: primary +58% / +123%; A +35% / +73%; B +26% / +48%.
One-year block bootstrap, primary: median drop -9%, 1-in-100 drop -24%, loss in 2% of years (from past
days that helped choose the rule, so optimistic).
Small account: minimum order raised to 5% of the account (about $100 at $2,000): primary Calmar 3.24,
A 1.67, B 1.66. $100k: median order 0.003% of the hour's volume; 0.6% of orders exceed 1% (thin DOGE hours).

## Outside check on years never used in any choice: 2017-09..2020-09, Binance spot 1h, coarser re-implementation
| rule | 2017-09..2020-09 | same code 2020-10..2025-12 |
|---|---|---|
| A with trend filter | +25%/yr, drop 31%, Calmar 0.81, Sharpe 1.15 (1h later: 0.78) | +66%, Calmar 2.64 |
| A without filter | +20%, Calmar 0.62 | +74%, 1.72 |
| B with trend filter | +5%, drop 7%, Calmar 0.77 (1h later: +1%, 0.07) | +16%, 1.60 |
| B without filter | +0.4%, drop 34%, Calmar 0.01 | +25%, 0.90 |
(sizes in this table are the unscaled R=1% ones; compare Calmar and Sharpe, not CAGR across tables)

## Past and plan
Plan per PROTOCOL 9, taken as the lower figure and with the 0.25 factor (the combination and the choices
are mine): primary about +12%/yr, A about +8..15%, B about +6%. The backtest figures are NOT the plan.

## Why it could keep working
A: trend persistence inside the day when a move is unusual for that time of day: late buyers, short
stop-outs and option / leverage hedging push the same way; published for stock indices (Zarattini et al).
The other side is whoever sells into strength. B: forced sellers (liquidations, stops) pay for immediacy;
the buyer carries the risk of the fall continuing. Capacity of both is large next to this account.

## Weak points
- Chosen after seeing both periods: long only, trend filter, session hours, 90-day volatility, majors.
  The confirm years are therefore not untouched; only 2017-2020 and the sealed year are.
- A is long only and earns mostly in bull markets (2021 is most of it). Right tail: the best 5% of trades
  make more than all of the profit after 2023; missing the 30 best days cuts A from +73% to +12% (R=1%).
- A is cost sensitive: about 95-120 orders a week; +10 bps slippage per fill gives Calmar 0.94 (R=1%),
  +25 bps gives 0.10. Breakouts fill into momentum, so measure real slippage before trusting it.
- B is rare (about 2 months' worth of days in market a year per coin), flat before 2020, loses half its
  growth at 1h late, and crash fills may be far worse than modelled (+25 bps: Calmar 0.94).
- Universe is the seven coins that are big today (SOL, DOGE, BNB are survivors). Without SOL or DOGE both
  rules stay positive (A Calmar 1.46 / 1.78, B 1.59 / 1.29).
- A live bot must keep 45 member states per coin (27 + 18) and net them; restart must rebuild them from bars.

## Next tests
1. Real fill study: 5m bars after each past signal against order-book or trade data (slippage in breakouts and crashes).
2. B with open-interest / liquidation data (deriv pack was still empty when this ran): buy only when OI fell.
3. A on spot for the long side in high-funding periods; a smaller ensemble (9 members) to cut order count.
4. The same two rules, frozen, on the next 10-20 coins by volume as of each date (needs a point-in-time list).
5. How A overlaps the plain daily trend book (both are long in up-trends): correlation and joint account.

## Round 2: final entry (strategies/intraday_momo/final.py, 2026-12-26; research years only)
The audited primary with no setting changed: a coin is held only while tradable (median traded dollars of the
last 30 days: $100M to enter, $50M to stay), and 8 settings are exposed for the judge. Figures are size 1.0,
2020-10-01..2025-12-25, unless said. research/intraday_momo/AUDIT.md was not on disk; the findings used are
those given in the round-2 task.
**Judge: all seven marks pass (abcdefg).** Official size x0.91 (25% in-bar drop): **+50.1%/yr**, Sharpe 2.39,
since 2022 +35.2%/yr. Plan (Sharpe x 0.25 at that size): about **+9%/yr**, not the backtest figure.
Neighbours: 16 of 16 grow, middle Calmar 2.02 (entry 2.08). Halves: Calmar 2.05 / 3.97. Orders: 100% under 1%
of the hour, largest 0.41%. $2,000 account: all of the growth at $5 minimums, 89% at Binance's minimums.

| | growth/yr | worst drop (in-bar) | Calmar | Sharpe |
|---|---|---|---|---|
| audited primary | +77.3% | -24.9% | 3.55 | 2.66 |
| + settings exposed, deterministic (targets identical, 22,216 rows) | +77.3% | -24.9% | 3.55 | 2.66 |
| + liquidity rule = final | +55.9% | -27.2% | 2.08 | 2.38 |
| primary from 2022 | +43.3% | close -21.8% | 1.99 | 1.90 |
| final from 2022 | +39.1% | close -26.9% | 1.45 | 1.78 |
| final, btc eth xrp ada bnb only | +35.6% | -21.7% | 1.67 | 2.14 |
| final at 3x cost | +28.3% | **-39.4%** | 0.72 | 1.40 |
| final 15 minutes late | +50.7% | -24.9% | 2.06 | 2.22 |
| final 30 minutes late | +43.4% | -25.9% | 1.70 | 1.97 |

| year | 2020 (Oct-) | 2021 | 2022 | 2023 | 2024 | 2025 (to 12-25) |
|---|---|---|---|---|---|---|
| audited primary | +30.9% | +265.8% | -2.5% | +42.5% | +143.8% | +23.7% |
| final | +8.4% | +153.7% | -2.5% | +26.5% | +143.8% | +23.7% |

- **What the liquidity rule costs.** In 2020 only BTC and ETH (XRP part of the time) could be held; SOL, DOGE,
  BNB came in during early 2021. The rule takes 21 points a year off the round-1 figure, mostly in 2020 and 2021.
- **The gap since 2022 (4 points of growth, drop 27% against 22%) is SOL alone.** Without SOL the two books are
  identical from 2022 (+35.5%/yr). SOL was off for 130 days (2022-12-11..01-20, 2023-06-04..07-20,
  2023-09-18..10-29), including part of its late-2023 rise: SOL alone made +20.5% in 2023 in the primary and
  +6.7% in the final. This lab measures SOL with SPOT volume, so on perpetual volume the gate might have stayed
  on (not tested). No other coin was ever off after 2021.
- Survivorship: the five old large coins still make +35.6%/yr (+24.4%/yr from 2022, Calmar 1.14); DOGE and SOL
  carry much of the rest (without DOGE +41.2%/yr, without SOL +49.9%/yr).
- First day holding anything: 2019-10-27 in the warm-up data (BTC); 2020-10-09 inside the judge's window.
- **Still open.** Rebound fills: price had already risen 37 bps in the 5 minutes before the modelled fill, and
  the entry bar's high was 100 bps above the fill on average (round-1 audit). No rule was added; late orders do
  not measure it. At 3x cost the drop passes the 35% budget. About 112 orders a week.
