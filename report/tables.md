# Tables for the report

Made from results/freeze/freeze.json and results\sealed.

## Books
| book | size | past a year | since 2022 | Sharpe | plan a year | plan, haircut alone | sealed year | sealed worst drop | mark |
|---|---|---|---|---|---|---|---|---|---|
| found_trend | x1.54 | +55.4% | +41.9% | 1.83 | +8.9% | +8.9% | +37.0% | -16.8% | CONFIRMED |
| trend_slow | x1.04 | +41.2% | +19.2% | 1.72 | +15.3% | +15.3% | -5.3% | -8.0% | NOT CONFIRMED |
| macro_fed | x1.38 | +47.5% | +30.3% | 1.85 | +8.1% | +8.1% | -1.8% | -12.7% | NOT CONFIRMED |
| xsection | x1.76 | +74.5% | +51.1% | 1.90 | +0.3% (wf) | +10.6% | -1.1% | -13.3% | NOT CONFIRMED |
| carry_funding | x1.46 | +40.8% | +42.7% | 1.61 | +2.4% (wf) | +15.0% | -7.9% | -14.6% | NOT CONFIRMED |
| intraday_momo | x1.00 | +61.6% | +43.3% | 2.49 | +1.4% (wf) | +11.0% | +14.6% | -17.9% | CONFIRMED |
| intraday_clock | x1.41 | +39.7% | +31.4% | 1.72 | +7.0% | +7.0% | -2.1% | -20.6% | NOT CONFIRMED |
| volatility | x0.56 | +18.4% | +10.9% | 1.19 | +3.4% | +3.4% | +2.4% | -8.9% | NOT CONFIRMED |
| events | x1.37 | +25.5% | +20.9% | 1.35 | -3.3% (wf) | +4.6% | +20.5% | -8.8% | CONFIRMED |
| cycle_value | x0.61 | +26.1% | +16.0% | 1.43 | +4.8% | +4.8% | -15.9% | -25.0% | NOT VALID |
| cycle_clock (seen) | x0.70 | +47.3% | +31.5% | 1.52 | +6.9% | +6.9% | -3.3% | -5.8% | NOT CONFIRMED |
| positioning (seen) | x1.19 | +36.0% | +49.8% | 1.51 | +6.1% | +6.1% | -4.2% | -16.1% | NOT CONFIRMED |
| wide_trend | x0.81 | +21.7% | +15.0% | 0.87 | +0.2% (wf) | +7.1% | +23.8% | -24.3% | CONFIRMED |
| wide_xsection | x3.45 | +40.2% | +33.2% | 1.44 | +0.6% (wf) | +6.2% | -39.5% | -41.1% | FAILED |
| mix | x2.50 | +128.9% | +94.2% | 3.36 | +11.1% | +21.8% | +15.9% | -14.8% | CONFIRMED |
| mix_plan | x2.23 | +102.3% | +74.5% | 3.04 | +13.8% | +22.9% | -2.0% | -11.4% | NOT CONFIRMED |
| mix_majors | x2.88 | +171.6% | +125.0% | 3.46 | +13.0% | +23.9% | +26.8% | -21.1% | CONFIRMED |
| mix_plan_majors | x2.47 | +123.7% | +91.9% | 3.10 | +16.6% | +24.9% | +0.7% | -15.7% | NOT CONFIRMED |
| mix_blind | x2.17 | +98.9% | +65.7% | 3.27 | +8.5% | +18.1% | +9.9% | -12.8% | NOT VALID |
| mix_plan_blind | x1.93 | +77.4% | +51.0% | 2.91 | +11.0% | +19.0% | -6.3% | -11.7% | NOT CONFIRMED |
| base_trend | x0.40 | +12.3% | +5.6% | 0.92 | n/a | n/a | +27.8% | -12.5% | CONFIRMED |
| base_btc_hold | x0.07 | +8.1% | +5.2% | 0.61 | n/a | n/a | -3.1% | -4.4% | NOT CONFIRMED |
| base_btc_200d | x0.22 | +9.8% | +7.2% | 0.99 | n/a | n/a | +0.8% | -4.3% | NOT CONFIRMED |
| base_wide_trend | x0.97 | +18.6% | +12.0% | 0.87 | n/a | n/a | +36.8% | -20.0% | CONFIRMED |

## What the two mixes hold
- **mix** (x2.50): xsection 7%, found_trend 9%, intraday_momo 11%, wide_xsection 9%, cycle_clock 8%, events 12%, volatility 15%, wide_trend 8%, intraday_clock 11%, positioning 10%. Left out for moving too closely with one already taken: macro_fed, trend_slow, carry_funding, cycle_value.
- **mix_plan** (x2.23): trend_slow 11%, intraday_clock 12%, cycle_clock 9%, positioning 11%, volatility 16%, carry_funding 11%, intraday_momo 12%, wide_xsection 9%, wide_trend 9%. Left out for moving too closely with one already taken: macro_fed, found_trend, cycle_value, xsection.
- **mix_majors** (x2.88): xsection 8%, found_trend 10%, intraday_momo 13%, cycle_clock 10%, events 15%, volatility 18%, intraday_clock 13%, positioning 12%. Left out for moving too closely with one already taken: macro_fed, trend_slow, carry_funding, cycle_value.
- **mix_plan_majors** (x2.47): trend_slow 14%, intraday_clock 14%, cycle_clock 11%, positioning 14%, volatility 20%, carry_funding 13%, intraday_momo 15%. Left out for moving too closely with one already taken: macro_fed, found_trend, cycle_value, xsection.
- **mix_blind** (x2.17): xsection 7%, found_trend 9%, intraday_momo 12%, wide_xsection 9%, cycle_value 14%, events 13%, volatility 16%, wide_trend 9%, intraday_clock 11%. Left out for moving too closely with one already taken: macro_fed, trend_slow, carry_funding.
- **mix_plan_blind** (x1.93): trend_slow 12%, intraday_clock 12%, cycle_value 15%, volatility 17%, carry_funding 11%, intraday_momo 13%, wide_xsection 10%, wide_trend 10%. Left out for moving too closely with one already taken: macro_fed, found_trend, xsection.

## The mixes at three sizes
| book | size for a worst past drop of | size | past a year | sealed year | sealed worst drop |
|---|---|---|---|---|---|
| mix | 20% | x1.98 | +94.3% | +13.0% | -11.6% |
| mix | 25% (official) | x2.50 | +128.9% | +15.9% | -14.8% |
| mix | 35% | x3.62 | +223.7% | +22.0% | -20.2% |
| mix_plan | 20% | x1.79 | +75.4% | -0.8% | -8.8% |
| mix_plan | 25% (official) | x2.23 | +102.3% | -2.0% | -11.4% |
| mix_plan | 35% | x3.23 | +171.8% | -4.4% | -15.6% |
| mix_majors | 20% | x2.26 | +120.9% | +21.5% | -16.9% |
| mix_majors | 25% (official) | x2.88 | +171.6% | +26.8% | -21.1% |
| mix_majors | 35% | x4.16 | +306.8% | +38.2% | -29.3% |
| mix_plan_majors | 20% | x1.95 | +90.1% | +0.8% | -12.5% |
| mix_plan_majors | 25% (official) | x2.47 | +123.7% | +0.7% | -15.7% |
| mix_plan_majors | 35% | x3.58 | +209.3% | -0.5% | -22.0% |
| mix_blind | 20% | x1.67 | +68.2% | +8.1% | -9.9% |
| mix_blind | 25% (official) | x2.17 | +98.9% | +9.9% | -12.8% |
| mix_blind | 35% | x3.07 | +164.5% | +11.1% | -18.2% |
| mix_plan_blind | 20% | x1.53 | +55.4% | -4.6% | -9.6% |
| mix_plan_blind | 25% (official) | x1.93 | +77.4% | -6.3% | -11.7% |
| mix_plan_blind | 35% | x2.78 | +125.1% | -11.9% | -17.7% |

## If only the plan arrives: how deep can the drop get
| book | size | chance of a drop beyond 35% within 1 year | within 3 years | middle 1-year growth | at HALF size: within 1 year | within 3 years |
|---|---|---|---|---|---|---|
| mix | x2.50 | 19% | 69% | +7.1% | 0% | 11% |
| mix_plan | x2.23 | 11% | 54% | +9.2% | 0% | 5% |
| mix_majors | x2.88 | 31% | 81% | +10.1% | 1% | 20% |
| mix_plan_majors | x2.47 | 18% | 64% | +12.6% | 0% | 9% |
| mix_blind | x2.17 | 9% | 53% | +4.9% | 0% | 5% |
| mix_plan_blind | x1.93 | 4% | 38% | +7.5% | 0% | 1% |

## Each mix at three sizes, under three readings of the future
| book | size | past a year | kinder plan a year | cautious plan a year | drop beyond 35% within 3 years: past repeats | kinder plan | cautious plan |
|---|---|---|---|---|---|---|---|
| mix | half the official size: x1.25 | +52.5% | +10.1% | +5.2% | 0% | 4% | 11% |
| mix | official (worst past drop 25%): x2.50 | +128.9% | +19.4% | +9.1% | 0% | 50% | 69% |
| mix | worst past drop 35%: x3.62 | +223.8% | +26.5% | +11.1% | 0% | 84% | 94% |
| mix_plan | half the official size: x1.12 | +43.3% | +10.4% | +6.4% | 0% | 1% | 5% |
| mix_plan | official (worst past drop 25%): x2.23 | +102.3% | +20.2% | +11.6% | 0% | 36% | 54% |
| mix_plan | worst past drop 35%: x3.23 | +172.0% | +28.3% | +15.3% | 0% | 75% | 87% |
| mix_majors | half the official size: x1.44 | +66.7% | +11.8% | +6.8% | 0% | 10% | 20% |
| mix_majors | official (worst past drop 25%): x2.88 | +171.6% | +22.5% | +11.7% | 0% | 68% | 81% |
| mix_majors | worst past drop 35%: x4.16 | +312.5% | +30.3% | +14.0% | 1% | 94% | 97% |
| mix_plan_majors | half the official size: x1.24 | +51.0% | +12.1% | +8.3% | 0% | 4% | 9% |
| mix_plan_majors | official (worst past drop 25%): x2.47 | +123.7% | +23.4% | +15.2% | 0% | 49% | 64% |
| mix_plan_majors | worst past drop 35%: x3.58 | +213.2% | +32.5% | +20.0% | 1% | 85% | 92% |
| mix_blind | half the official size: x1.08 | +41.9% | +8.4% | +4.0% | 0% | 1% | 5% |
| mix_blind | official (worst past drop 25%): x2.17 | +98.9% | +16.2% | +6.9% | 0% | 31% | 53% |
| mix_blind | worst past drop 35%: x3.07 | +161.6% | +22.1% | +8.5% | 0% | 67% | 84% |
| mix_plan_blind | half the official size: x0.96 | +33.9% | +8.6% | +5.0% | 0% | 0% | 1% |
| mix_plan_blind | official (worst past drop 25%): x1.93 | +77.4% | +16.7% | +9.1% | 0% | 20% | 38% |
| mix_plan_blind | worst past drop 35%: x2.78 | +125.5% | +23.3% | +11.8% | 0% | 55% | 75% |

## Which size grows fastest with the 35% stop applied (fixed before the sealed year)
Recommended book (item 20 c): **mix_plan_majors**. The table was made 2026-12-26T12:47 UTC from the research years only.

**mix_plan_majors** (past Sharpe 3.10; retired at 35% under the highest 5-minute mark; three years, 4000 paths drawn from 1912 past days)

| share of the past edge that lasts | half (x1.24): growth a year, retired | official (x2.47): growth a year, retired | 35% (x3.58): growth a year, retired | best |
|---|---|---|---|---|
| 0.05 | +1%, 27% | -1%, 89% | -2%, 100% | half |
| 0.10 | +3%, 20% | +2%, 85% | -0%, 99% | half |
| 0.15 | +5%, 14% | +4%, 80% | +2%, 98% | half |
| 0.20 | +8%, 9% | +8%, 73% | +4%, 97% | half |
| 0.25 | +10%, 6% | +12%, 65% | +7%, 96% | official |
| 0.30 | +13%, 3% | +16%, 57% | +10%, 93% | official |
| 0.35 | +15%, 2% | +21%, 47% | +15%, 89% | official |
| 0.40 | +18%, 1% | +27%, 39% | +20%, 85% | official |
| 0.45 | +20%, 0% | +34%, 31% | +27%, 79% | official |
| 0.50 | +23%, 0% | +41%, 23% | +35%, 72% | official |
| 0.55 | +25%, 0% | +48%, 17% | +44%, 65% | official |
| 0.60 | +28%, 0% | +56%, 12% | +55%, 58% | official |
| 0.65 | +31%, 0% | +64%, 8% | +67%, 50% | 35% |
| 0.70 | +34%, 0% | +72%, 5% | +82%, 41% | 35% |
| 0.75 | +37%, 0% | +80%, 3% | +98%, 34% | 35% |
| 0.80 | +40%, 0% | +89%, 2% | +115%, 27% | 35% |
| 0.85 | +43%, 0% | +98%, 1% | +133%, 22% | 35% |
| 0.90 | +46%, 0% | +107%, 1% | +153%, 17% | 35% |
| 0.95 | +49%, 0% | +116%, 0% | +173%, 13% | 35% |
| 1.00 | +52%, 0% | +126%, 0% | +195%, 10% | 35% |

The new year: Sharpe 0.12 against 3.10 in the past (ratio 0.04); believed share 0.75 x 0.30 + 0.25 x 0.04 = 0.23; table row 0.20; **size by the rule: half (x1.24)**.

| size | new year: growth | worst drop |
|---|---|---|
| half (x1.24) | +1.1% | -8.0% (in-bar) |
| official (x2.47) | +0.7% | -15.7% (in-bar) |
| 35% (x3.58) | -0.5% | -22.0% (in-bar) |

Growth above is before the loan charge on spot held above the account's own money (none for this book).

## Sealed year under stress, and the largest single-coin holdings
| book | sealed year | double cost | 15 min late | 1 hour late | orders a week | largest long | largest short | if that short doubles |
|---|---|---|---|---|---|---|---|---|
| found_trend | +37.0% | +29.9% | +36.8% | +38.4% | 51 | 40% btc | 26% bnb | -26% |
| trend_slow | -5.3% | -5.7% | -5.6% | -5.6% | 9 | 15% bnb | none | no loss |
| macro_fed | -1.8% | -2.9% | -2.2% | -2.2% | 10 | 23% btc | none | no loss |
| xsection | -1.1% | -8.4% | -0.3% | -1.1% | 166 | 56% ada | 52% xrp | -52% |
| carry_funding | -7.9% | -12.9% | -8.2% | -9.6% | 39 | 60% bnb | 67% bnb | -67% |
| intraday_momo | +14.6% | +4.7% | +14.0% | +11.9% | 114 | 48% bnb | none | no loss |
| intraday_clock | -2.1% | -6.5% | -2.2% | -8.5% | 20 | 20% ada | none | no loss |
| volatility | +2.4% | +1.8% | +3.6% | +3.0% | 17 | 8% ada | none | no loss |
| events | +20.5% | +19.3% | +20.5% | +20.1% | 2 | 69% btc | 69% btc | -69% |
| cycle_value | -15.9% | -16.0% | -15.7% | -16.0% | 2 | 48% btc | none | no loss |
| cycle_clock | -3.3% | -3.6% | -3.3% | -3.0% | 2 | 105% btc | none | no loss |
| positioning | -4.2% | -10.0% | -4.0% | -4.8% | 25 | 30% ada | 30% ada | -30% |
| wide_trend | +23.8% | +20.1% | +22.3% | +22.4% | 48 | 8% btc | 8% ada | -8% |
| wide_xsection | -39.5% | -41.2% | -39.3% | -38.4% | 77 | 117% btc | 11% xrp | -11% |
| mix | +15.9% | +7.3% | +15.8% | +11.3% | 174 | 67% btc | 35% eth | -35% |
| mix_plan | -2.0% | -8.2% | -2.1% | -5.4% | 148 | 66% btc | 19% xrp | -19% |
| mix_majors | +26.8% | +14.3% | +27.3% | +22.8% | 196 | 80% btc | 49% eth | -49% |
| mix_plan_majors | +0.7% | -7.2% | +1.2% | -3.2% | 159 | 64% btc | 26% xrp | -26% |
| mix_blind | +9.9% | +3.9% | +10.2% | +8.2% | 143 | 52% btc | 25% eth | -25% |
| mix_plan_blind | -6.3% | -10.7% | -5.9% | -8.6% | 128 | 43% btc | 13% bnb | -13% |
| base_trend | +27.8% | +26.0% | +26.5% | +28.7% | 12 | 13% btc | 19% eth | -19% |
| base_btc_hold | -3.1% | -3.1% | -3.1% | -3.1% | 0 | 7% btc | none | no loss |
| base_btc_200d | +0.8% | +0.8% | +0.7% | +0.7% | 1 | 22% btc | none | no loss |
| base_wide_trend | +36.8% | +32.6% | +35.7% | +38.2% | 45 | 24% btc | 24% btc | -24% |

## Calendar years of each book's one continuous account
| book | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| found_trend | +20% | +107% | +17% | +60% | +106% | +4% | +38% |
| trend_slow | +18% | +156% | -5% | +27% | +76% | -6% | -5% |
| macro_fed | +25% | +114% | -4% | +40% | +91% | +12% | -2% |
| xsection | +0% | +258% | +36% | +85% | +86% | +11% | -2% |
| carry_funding | +0% | +46% | +28% | +65% | +71% | +16% | -9% |
| intraday_momo | +9% | +170% | -2% | +43% | +144% | +24% | +15% |
| intraday_clock | +6% | +84% | +47% | +41% | +55% | -8% | -2% |
| volatility | -0% | +60% | +6% | +4% | +20% | +15% | +2% |
| events | +18% | +31% | +18% | +2% | +46% | +20% | +21% |
| cycle_value | +49% | +25% | -13% | +53% | +35% | +0% | -16% |
| cycle_clock | +91% | +34% | -8% | +85% | +75% | -0% | -3% |
| positioning | +0% | +0% | +38% | +22% | +76% | +66% | -3% |
| wide_trend | +6% | +50% | +18% | +18% | +18% | +6% | +24% |
| wide_xsection | +11% | +70% | +6% | +15% | +82% | +39% | -39% |
| mix | +35% | +305% | +51% | +98% | +253% | +33% | +17% |
| mix_plan | +27% | +245% | +33% | +90% | +195% | +22% | -1% |
| mix_majors | +44% | +416% | +64% | +132% | +360% | +44% | +27% |
| mix_plan_majors | +33% | +282% | +39% | +110% | +253% | +30% | +1% |
| mix_blind | +31% | +276% | +30% | +84% | +168% | +16% | +12% |
| mix_plan_blind | +24% | +215% | +18% | +72% | +127% | +12% | -5% |
| base_trend | +13% | +30% | +2% | +1% | +17% | +2% | +28% |
| base_btc_hold | +12% | +10% | -16% | +16% | +27% | -2% | -17% |
| base_btc_200d | +26% | -1% | +0% | +17% | +16% | -3% | +1% |
| base_wide_trend | +14% | +36% | +12% | +25% | +14% | -2% | +38% |

## Everything that was tried, against what was picked
| family | variants tried | of them growing | average growth a year (size 1) | average Sharpe | the picked rule's Sharpe | blind walk-forward Sharpe |
|---|---|---|---|---|---|---|
| carry_funding | 776 | 73% | +6.7% | 2.71 | 1.61 | 0.22 |
| cycle_clock | 735 | 100% | +65.6% | 1.24 | 1.52 | 1.00 |
| cycle_value | 3,072 | 99% | +61.8% | 1.30 | 1.43 | 0.56 |
| events | 570 | 92% | +22.3% | 1.02 | 1.35 | -0.10 |
| intraday_clock | 3,716 | 91% | +20.7% | 0.86 | 1.72 | n/a |
| intraday_momo | 1,756 | 73% | +13.6% | 0.54 | 2.49 | 0.17 |
| macro_fed | 1,178 | 99% | +36.4% | 1.29 | 1.85 | 0.72 |
| ml_combo (no finalist) | 1,179 | 62% | +2.8% | 0.16 | n/a | n/a |
| positioning | 2,088 | 32% | -7.9% | -0.20 | 1.51 | 1.26 |
| trend_slow | 967 | 96% | +44.4% | 1.29 | 1.72 | 0.99 |
| found_trend | 1,983 | 98% | +29.4% | 1.31 | 1.83 | 0.55 |
| volatility | 524 | 89% | +19.8% | 0.71 | 1.19 | 0.39 |
| wide_shock (no finalist) | 458 | 31% | -14.1% | -0.09 | n/a | n/a |
| wide_transfer (no finalist) | 28 | 100% | +24.4% | 1.40 | n/a | n/a |
| wide_trend | 1,252 | 95% | +17.1% | 0.78 | 0.87 | 0.14 |
| wide_xsection | 1,230 | 77% | +7.1% | 0.56 | 1.44 | 0.15 |
| xsection | 944 | 68% | +13.6% | 0.36 | 1.90 | 0.17 |

## SOL volume correction, before and after
| final | size before | past a year before | size after | past a year after |
|---|---|---|---|---|
| carry_funding | x1.33 | +31.5% | x1.46 | +40.8% |
| events | x1.37 | +25.5% | x1.37 | +25.5% |
| intraday_clock | x1.41 | +33.5% | x1.41 | +39.7% |
| intraday_momo | x0.91 | +50.1% | x1.00 | +61.6% |
| macro_fed | x1.38 | +43.8% | x1.38 | +47.5% |
| trend_slow | x1.04 | +37.9% | x1.04 | +41.2% |
| found_trend | x1.54 | +49.5% | x1.54 | +55.4% |
| volatility | x0.56 | +17.1% | x0.56 | +18.4% |
| xsection | x1.76 | +64.9% | x1.76 | +74.5% |
