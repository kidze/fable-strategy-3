# Independent review of the lab's engine (2026-12-26)

Verdict: **the account arithmetic is right; the guards around it have holes.** No critical defect.
Files reviewed as they stood at 12:50 local time (config, data and score changed while the review ran;
the replay was rerun on the raised v2 costs). Scripts: `scratch/engine_review/`. Nothing in lab/ or tests/ was changed.

## 1. Own replay against lab.engine.simulate (r1.py, r2.py, own_replay.py)
Own panel built from the raw files, own bookkeeping (blocks between fills, no bar loop), costs typed from PROTOCOL.

| book (real research data, funding and costs on) | orders | max relative difference |
|---|---|---|
| daily long/short, 7 majors, 50-day sign | 6,905 | 2.0e-14 |
| daily long/short, 7 majors, oversized (dies) | 704 | 8.5e-15, same death bar |
| hourly flips btc eth sol, 1-hour sign | 85,664 | 2.9e-14 |
| hourly flips btc eth sol, 24-hour mean | 30,445 | 5.1e-14 |
| spot long only, 4 coins | 1,773 | 2.4e-15 |
| random off-grid decisions, NaN, cap, double cost, own end | 9,707 | 6.9e-15 |
| the same, one hour late | 13,020 | 2.0e-14 |
| hourly flips reversed, 3x | 118,986 | 1.5e-13 |

The harsh in-bar mark agrees equally well. Price + funding + cost parts add up to the equity change.

## 2. Timing: holds
- Decision 00:00:00 fills at the 00:05 open; 00:00:01, 00:04:59 and 00:05:00 all fill at the 00:10 open.
- Funding at 08:00 is paid by the position held before that bar's fill: decision 07:50 pays, 07:55 does not;
  a close decided 07:55 still pays, one decided 07:50 does not.
- bars() rows are labelled by close and complete (1h, 4h, 8h+2h, 1d, 1d+13h, 7d rebuilt with pandas: difference 0).
- At a cut no unclosed bar is visible; no row of the 74 outside series present is stamped after the end; the sealed scope refuses.

## 3. Look-ahead test (leaks.py, r4 to r6)
| strategy | default test | caught with other seeds |
|---|---|---|
| clean trend | passes | 0% (right) |
| shift(-1) on the daily return sign | caught 5/5 cuts | 100% |
| shift(-1) on a slow state, 3 coins | caught by 1 cut of 5 | 50% |
| **shift(-1) on a slow state, btc 100-day** | **MISSED** | 3% |
| **the same, rows only where it changes** | **MISSED** | 13% |
| centered window, sign / slope | caught | 100% |
| whole-sample z, as weight / as threshold | caught | 100% |
| row stamped at the bar's open; unclosed day used | caught | 100% / default seed only |
| 2-year yield on its reference date, as weight | caught | 100% |
| **2-year yield on its reference date, as on/off** | **MISSED** | 47% |
| CPI on its reference month, as weight / on-off | caught | 100% |
| **module-level cache not keyed by ctx** | **MISSED** | cannot be caught |
| **strategy builds its own Ctx()** | **MISSED** | cannot be caught |

Why: a one-step leak shows only on the last row before a cut, and only if the weight changes on that row. With 5
cuts and a state that changes on 4% of days the test nearly always looks where nothing happens. The missed btc
leak scores Calmar 4.25 against 0.97 for its honest twin. Cuts placed ON rows where the weights change caught it 8/8
and left the honest twin clean.

## 4. Metrics by hand: hold
Growth, worst drop, Calmar, Sharpe and in-bar drop equal the hand figures; halves, double cost and late runs too.

## 5. Panels: hold
Every research bar and settlement (not only the samples) equals raw + patch files, difference 0. Samples: 0 bad of 20
bars and 0 bad of 10 settlements per coin. No funding gap above 8 h, OHLC sane.
XRP patched days: seams within 1.4 bp, within 10 bp of spot. SOL patched bars: seams up to 2.1%, because the rest of
the SOL series is spot (99.98% of hourly closes identical to Binance spot) and the patches are perpetual prices.
This is a note about this lab's patches.

## 6. Money rules: hold
Cap (also with a leg left alone), order minimum, full close, dead account, carry-in, several decisions on one bar,
spot short refused. An order on an untradable bar is dropped, not deferred (no such bar exists today).

## Defects (none critical)
Major
1. checks.py:45 slow leaks missed (above). Fix: add about 20 cuts on rows where the full run's weights change.
2. checks.py:36,54 module cache / own Ctx() pass. Fix: fresh module per cut, cuts before the full run, refuse a Ctx() built inside make_weights.
3. data.py:183-185 zero funding rates become NaN. BNB: 5,386 settlements, 2,704 shown; mean -1.9%/yr instead of
   -1.0%; a 21-settlement mean is NaN 97% of the time. The engine's own funding payments are right.
4. engine.py:192 / longhist.py:65 a perpetual column on the long daily grid silently pays no funding: 1x BTC since
   2020-10 shows +49.5%/yr against +32.3% on the 5-minute grid. Fix: refuse perpetual columns there.
5. marks.py:121 (outside the brief) compares raw index integers: a weights index in microseconds (pandas 3 default of
   date_range) gives n_orders 0, and line 249 then passes the size check. Same weights in nanoseconds: only 54% of orders under 1%.
6. engine.py:58-68 `x:spot` is priced on the perpetual (GUIDE says so, the engine text does not). Spot against perp has no basis
   risk: Calmar 22.5, Sharpe 9.7; the real BTC basis alone costs a 1.5x book a 4.0% drop. The harsh mark errs the other
   way: -48.9% on that same riskless 1.5x book, so official sizing of hedged books means nothing.
7. data.py:101 + run.py:62 grid() arrays are writable and shared with the scoring run. A file that edits them passes the
   look-ahead test and is scored on edited data (+50.5% against +32.3%). Fix: writeable = False, fresh ctx for scoring.
Minor
8. score.py:67, marks.py:84 an account dead before mid-window makes halves() raise, so the failure never reaches the ledger.
9. build_panels.py:177 H = T - 365 days is recomputed at each rebuild: a data refresh would move the seal. Write H as a constant.
10. engine.py:293, metrics.py:34 statistics start at the first bar's close: entry cost and first-bar result are left out
    (on the daily grid, the whole first day).
11. metrics.py:82-85 31 December's result is booked in the next year; months shift the same way.
12. data.py:186, longhist.py:27,33 at a cut exactly on a settlement (or at 00:00 for the long bars) the newest row is missing
    or one hour old, so an honest strategy can fail by accident. Errs on the safe side.
13. checks.py:40 fewer than 10 decisions = fail, so the lab's own btc_hold baseline cannot pass.
14. longhist.py:57 invented flat days (exchange outages, 10 for ETH, 2018-2020) count as tradable; data.py:166 dollar_volume with
    an offset off the 5-minute clock returns bars from an arbitrary start instead of an error.
15. build_panels.py:89 SOL patches of another price kind (section 5): false jumps on 10 days, up to 2.1%.
