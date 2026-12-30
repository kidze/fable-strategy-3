# carry_funding: funding and basis (research years only, 2020-10-01 to 2025-12-26)

## Bottom line
- Funding ACROSS coins carries information that price does not. Alone it is decent (Calmar 1.04). Put
  half-and-half with price momentum it is the best thing found here (Calmar 2.26, Sharpe 1.75, every year up).
- Cash-and-carry is real but small and fading: +8.4%/yr, +5.6%/yr in the last two years, +2.6% in 2025,
  while 3-month T-bills paid 4.7% on average over those two years. It cannot be levered up.
- Funding over time adds nothing: hot funding does NOT precede lower returns (shorting it loses); the
  rebound after very negative funding is matched by the same count of price-only dip signals.

## Ideas in the order tried
| idea | variants | middle result | best | verdict |
|---|---|---|---|---|
| carry always on, each coin / BTC+ETH / all 7 | 9 | +8.9%/yr | XRP +10.0% | BTC+ETH +9.0%; SOL, BNB lose |
| carry: re-size band 0 to 60% | 12 | +7.6% | +9.7% | 20% band: cheaper, leg stays near its size |
| carry: hold only while funding pays (7 coins) | 60 | +6.3% | +7.9% | helps the 7-coin book, nothing on BTC+ETH |
| carry: held coins share the notional | 72 | +7.9% | +8.7% | no better than BTC+ETH, far worse margin |
| carry: BTC+ETH with filter | 45 | +7.9% | +9.1% | kept (alt2) as cheap protection |
| carry: top n payers | 96 | +4.0% | +8.5% | churn eats it |
| cross-section: long low / short high funding | 60 | +25% Sh 0.94 | +46% Sh 1.18 | 60/60 up; real (alt1) |
| the same on the past PRICE return (the twin) | 60 | -37% | -8% | 0/60: funding is not a price proxy |
| funding against the coin's own 90 days | 1 | +5%, Sh 0.35 | | no: the information is in the LEVEL |
| long after very negative funding | 48 | +14% Sh 0.90 | Sh 1.15 | rejected: price twin +16% Sh 0.86 |
| short after very high funding | 48 | -18% | -11% | rejected, 0/48 |
| cross-section funding + momentum mixes | 96 | +32% Calmar 1.5 | | primary; mix 0.5 median Calmar 1.83 |
| premium index as an early read of funding | 0 | | | deriv pack was not there; not tested |

## Walk-forward (each year's variant chosen on the years before it; 2022-2025)
| sweep | walk-forward CAGR / Calmar | average of all variants |
|---|---|---|
| xs_funding_momentum (primary) | +31.1% / 2.48 | +26.4% / 2.53 |
| xs_funding (alt1) | +1.7% / 0.03 (picked the concentrated 1-coin books) | +21.8% / 0.75 |
| carry_btceth_v4 (alt2) | +4.8% / artefact | +3.0% |
| ts_rebound | -11.1% | +8.6% |

## Entries (size x1; base / double cost / one hour late)
| entry | CAGR | drop (in-bar) | Calmar | Sharpe | x2 cost CAGR, Calmar | 1h late CAGR | marks |
|---|---|---|---|---|---|---|---|
| primary: funding + momentum ranks | +35.5% | -15.7% (-17.5%) | 2.26 | 1.75 | +32.0%, 2.00 | +34.6% | abcdefg |
| alt1: funding ranks only | +31.1% | -29.8% (-30.4%) | 1.04 | 1.16 | +25.6%, 0.86 | +31.5% | abcdefg |
| alt2: BTC+ETH cash-and-carry | +8.4% | -0.4% (-12.5%) | 20.7 | 9.3 | +7.6%, 5.04 | +8.4% | a-cdefg |

Official size (worst harsh drop 25%): primary x1.46 = +54%/yr, drop -22%, gross 0.89 average / 2.27 top
(20%: x1.15, +41%; 35%: x2.13, +84%). alt1 x0.80 = +25%/yr. alt2: none, see below.
Past / plan (PROTOCOL 9): primary +54% / about +19% at the 25% size (0.45 x Sharpe); alt1 +25% / about
+2% (its walk-forward); alt2 +8.4% / 3 to 5% at 66% notional.
Bootstrap of the primary at x1: middle worst drop -15%, one in twenty -23%.

## Primary: what was checked
- Look-ahead test passes; an independent daily-close recount gives +36.1%, Sharpe 1.74; delaying it
  1 / 2 / 3 / 5 whole days decays smoothly (Sharpe 1.51 / 1.26 / 1.05 / 0.80).
- Decision hour 5, 9, 13, 17, 21 UTC: Calmar 1.64 to 2.84. Leaving out any one coin: 1.45 to 2.26;
  without BNB and SOL: 1.59. Without its 10 best days +23%/yr.
- Mix 0 / 0.25 / 0.5 / 0.75 / 1: Calmar 1.35 / 2.19 / 2.26 / 1.60 / 1.04. Daily correlation of the two
  halves 0.06. All 10 neighbour settings grow (Calmar 1.55 to 2.47).
- By year: 2020 (3 months) +10, 2021 +67, 2022 +18, 2023 +41, 2024 +45, 2025 +10. Beta to BTC about 0.
- Funding is worth about 5 points a year of it (without funding cash flows +30.7%), costs about 4.
- Longs alone +47% (drop -36%), shorts alone -11%: a relative-value book, the short side is the hedge.
- Daily correlation: plain trend 0.19, other families' curves at that moment -0.07 to 0.26, alt1 0.76.

## Cash-and-carry (alt2): the answers
- Rule: per coin (BTC, ETH) hold long spot + short perp once 7-day funding > 5%/yr, drop it below 0.
- Cash: 66% spot, 34% futures wallet = short leg at 1.9x. No other spare cash. In a pair 89% of days.
- Funding income adds +9.1%/yr, costs take 0.8%/yr, price result zero (by construction here).
  Whole window +8.4%/yr, last two years +5.6%. By year 25 / 0.3 / 5 / 8 / 2.6 (2021-2025).
- The spot-perp gap, measured from real spot bars: adds +0.03%/yr, worst hour -1.0%, worst day -0.2%;
  drop with it -1.5% instead of -0.4%, Sharpe 8.7. Inside-the-hour gaps are not measured.
- Worst rise against a short leg since its last re-size: BTC +40%, ETH +38%; both legs together cost the
  futures wallet at most 20% of the account (it holds 34%). Unattended since opening: +336% / +1119%, so the
  daily re-size WITH a transfer from spot is part of the rule; a 1.9x leg dies near +50%.
- 7-coin versions would have been liquidated (DOGE +558% between re-sizes, wallet loss 56-64%).
- It cannot be sized to a 25% drop: spot needs cash. Ceiling about 75% notional (3x leg).
- The lab's harsh mark (-12.5%) puts spot at the bar's low and perp at its high together: not a real state.
- Fails mark b only because its whole drop is the entry cost, so doubling costs halves "Calmar".
- Not modelled: exchange failure, USDT break, auto-deleveraging of the short in a crash, borrow.

## Why it might keep working
Funding is the price the crowded side pays to stay levered. Coins that are expensive to hold long are the
ones retail already owns with borrowed money; the other side of this book sells them that leverage. It is a
published kind of rule (carry, momentum), needs no speed, and uses seven deep markets.

## Weak points
1. Seven coins chosen today as "majors": they are survivors and winners. No point-in-time universe here.
2. The funding half is mostly a LEVEL effect (long BNB on average +11% weight, short DOGE/XRP/ADA), so it
   is a few persistent bets more than a timing signal. Against the coin's own norm it barely works.
3. It is fading: the funding half alone lost 3% in 2025 (price momentum carried the mix, Sharpe 0.75).
4. Short legs in DOGE/XRP/SOL can jump by multiples between daily decisions; use cross margin and a small
   leverage. The in-bar mark takes this only one 5-minute bar at a time.
5. The momentum half belongs as much to a cross-section family as to this one: compare before mixing.
6. SOL's spot-perp gap could not be measured (its two price series coincide here).
7. Order size: 99% of orders under 0.5% of the hour's traded dollars; the single largest reached 20%.

## Next tests
Point-in-time universe of 20-30 liquid perps; premium index once the deriv pack exists; the mix on
Bybit / Hyperliquid funding; a per-coin stop or weight cap on the short side; the sealed year once, frozen.

## Ledger notes
The sweeps named carry_base, carry_filter, *_fixed, carry_band, carry_band_v3, carry_base_v3 are my own
bugs (funding not lined up; zero funding read as missing; an order that was never sent counted as sent).
Use the *_v4, xs_*, ts_* ones. Sweeps ran before the lab's 13:05 local update (zero-rate settlements,
equity start); the three entries were scored after it.

Files: carry_lib.py, signal_lib.py, sweep_carry.py, sweep_signal.py, describe*.py, basis_margin.py,
sizes.py, replay.py and their .txt outputs, all in research/carry_funding/.

## Round 2: final entry (strategies/carry_funding/final.py)
**FAILS: marks a to f pass, g (order size) fails.** Nothing was changed to get round it. Changes from primary:
liquidity rule (also after the 3-day average); nothing held under 4 tradable coins (was 5); ties rounded to 10
decimals. All numbers and neighbour steps are primary's. Look-ahead passes (25 cuts). All 10 neighbours grow
(middle Calmar 1.28); halves 1.56 / 1.62; 35 orders a week; a $2,000 account keeps all the growth.

| judge, 2020-10-01 to H | growth/yr | drop (in-bar) | Calmar | Sharpe |
|---|---|---|---|---|
| size x1 (double cost +20.1%, 15 min late +23.3%, 1 h late +22.7%) | +23.2% | -17.5% (-19.1%) | 1.33 | 1.45 |
| official size x1.33 | +31.5% | (-25.0%) | 1.38 | 1.45 |
| official size from 2022 | +30.4% | | 1.33 | 1.41 |

Past +31%/yr; **plan about +12%** (0.45 x Sharpe). The old walk-forward had no liquidity rule, so is not used.
**Why g fails:** 3 of 10,267 orders exceed 1% of the hour, one after 2021: 2023-06-04, the rule closing the whole
SOL position at once ($15k against $1.25M = 1.22%). SOL volume here is spot only before 2026-05; the real
perpetual was not measured. primary also fails g under the present judge (1.41%, SOL, 2022-12-25).

| size x1: each change alone, then all | growth | in-bar drop | Calmar | Sharpe |
|---|---|---|---|---|
| audited primary | +35.5% | -17.5% | 2.26 | 1.75 |
| + tie rounding only (moves a weight by 0.003 at most) | +35.5% | -17.5% | 2.26 | 1.75 |
| + floor of 4 coins only | +35.5% | -17.5% | 2.26 | 1.75 |
| + liquidity rule only (floor 5) | +23.4% | -19.1% | 1.34 | 1.46 |
| final (all; exposing settings changes nothing) | +23.2% | -19.1% | 1.33 | 1.45 |

| by year, size x1 | 2020 (3 mo) | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| audited | +10% | +67% | +18% | +41% | +45% | +10% |
| final | 0% | +33% | +19% | +18% | +45% | +10% |
| final rules on btc eth xrp ada bnb only | 0% | +38% | +26% | +6% | +56% | +23% |

| size x1 | growth | in-bar drop | Calmar | Sharpe |
|---|---|---|---|---|
| audited from 2022 | +28.0% | -17.5% | 1.78 | 1.68 |
| final from 2022 | +22.4% | -19.1% | 1.28 | 1.40 |
| five coins (survivorship check), whole window | +27.3% | -21.5% | 1.37 | 1.39 |

- **The 5.6-point gap from 2022 is SOL.** It alone was out on 130 days: 2022-12-11 to 2023-01-21 (SOL +83%),
  2023-06-04 to 07-21 (+19%), 2023-09-18 to 10-30 (+74%). The audited book was long SOL on average and made
  about half its SOL price result since 2022 on those days (+22 of +42 points). 2024-25 are identical. Spot-only
  volume probably shut SOL out more than real perpetual volume would have.
- Five coins: no dependence on SOL or DOGE (more growth, deeper drop), but all five are known survivors.
- First day holding anything in the window: 2021-01-06 (flat from 2020-10-01); before the window 37 days from
  2020-08-11. A dropped coin goes to zero at once, so the book is briefly not neutral (net up to 8%).
- Scripts: scratch/carry_funding/final_measure.py, final_gap.py (figures in final_measure.json).
