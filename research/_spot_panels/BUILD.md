# Spot 5-minute panels (built 2026-12-26)

## READ FIRST: the lab's SOL "perpetual" panel is spot data up to 2026-04-30

`data/panels/{close,...}.npy`, column `sol`, has the same close as Binance SPOT on 99.8-100% of bars in every
month from 2020-08 to 2026-04. From 2026-05-01 it is the real perpetual. Checked against Binance's futures
archive (2021-05, 2023-01, 2025-06: the lab panel equals spot and differs from the real perp by a median of
5-10 bps; 2023-01 p99 91 bps; 2026-06: the lab panel equals the real perp). See `followup.txt`.

So a SOL spot-against-perp hedge still shows no gap risk before 2026-05, even with the new spot panels, and
every SOL perpetual result before that date is priced on spot (funding is the real one). The perpetual panels
were not changed. No other coin shows this (most identical month: ada 24%, price-step coincidences).

## What was built

- `data/panels/spot_{open,high,low,close,volume,valid}.npy`, float64 [767,654 x 9], on `ts.npy`, coin order
  `lab.config.COINS`; `data/panels/spot_meta.json` (holes per day, sources).
- Same conventions as the perpetual panels. Volume in the base coin.
- Script: `scripts/build_spot_panels.py` (`--offline` rebuilds from `data/spot_raw/`, 252 MB; `--overwrite`
  is needed to replace existing panel files). The offline rebuild was identical to the online build.
- Sources: Binance spot monthly and daily archive files; REST klines for the last 61 bars (2026-12-26).
- Check: `verify.py` writes `verify.txt` (by year, widest days, structure).

## Table (gap = |spot close / perp close - 1| in bps, bars where both are valid)

| coin | bars | first bar | holes in life | median | p99 | max | corr lag-1 / 0 / +1 |
|---|---|---|---|---|---|---|---|
| btc | 767,140 | 2019-09-08 17:55 | 514 | 4.56 | 16.88 | 420 | -0.03 / 0.995 / -0.03 |
| eth | 767,140 | 2019-09-08 17:55 | 514 | 4.67 | 21.61 | 1975 | -0.02 / 0.981 / -0.03 |
| sol | 670,170 | 2020-08-11 06:00 | 283 | 0.00 (see above) | 7.40 | 89 | -0.02 / 1.000 / -0.02 |
| xrp | 767,140 | 2019-09-08 17:55 | 514 | 5.57 | 29.18 | 1370 | -0.02 / 0.989 / -0.03 |
| ada | 767,140 | 2019-09-08 17:55 | 514 | 6.08 | 28.40 | 3005 | -0.03 / 0.987 / -0.03 |
| doge | 767,140 | 2019-09-08 17:55 | 514 | 5.30 | 34.36 | 907 | -0.03 / 0.988 / -0.03 |
| bnb | 767,140 | 2019-09-08 17:55 | 514 | 5.53 | 31.70 | 1237 | -0.03 / 0.982 / -0.04 |
| hype | 26,713 | 2026-09-24 11:00 | 0 | 4.87 | 11.05 | 24 | -0.02 / 0.997 / -0.02 |
| fartcoin | 0 | none | - | - | - | - | - |

Every coin's last bar opens 2026-12-26 05:00 UTC.

## Odd things, and what to watch when using these

- Holes (514 bars on 17 days, 2019-11 to 2023-03) have no kline in the monthly files, the daily files or REST:
  exchange downtime. The perpetual traded through them, so a hedge cannot fill its spot leg there.
- HYPE spot on Binance starts only 2026-09-24 (under 3 months, all inside the sealed year); the perp starts
  2025-05-30. Before that `hype:spot` is NaN. FARTCOIN has no Binance spot market (all NaN, valid 0).
- BTC ETH XRP ADA DOGE BNB spot begins at the grid start, earlier than most of their perps.
- The wide gaps are crash bars and perp launch days (2021-05-19, 2025-10-10 for XRP, 2019-11-27 for ETH).
  These are closes; a harsh mark on highs and lows of two different markets can be wider.
- One month has a weak lag-0 correlation: eth 2019-11 (0.23, still the best lag), the perp's first four days.
- Real bars with zero volume are kept as valid 1: DOGE 13,310 (mostly 2019-20, thin market), SOL 191,
  ADA 133, the other majors 42.
- The account does not yet use these panels: `lab/` was not edited.
