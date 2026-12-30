"""Execution facts for the 9 coins on Binance, Bybit, OKX and Hyperliquid -> data/ext/venues/.

    .venv/Scripts/python.exe -X utf8 scripts/ext/venues.py

Public market-data endpoints only (no keys, no accounts, no orders). One run takes about 4 minutes:
instrument rules, then 12 order-book snapshots 20 s apart. Running it again replaces the pack with "now".
Fees, rate limits and order types are hand-checked text (date below); they are NOT re-checked by a run.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "venues"
SCRATCH = ROOT / "scratch" / "venues"
COINS = "BTC ETH SOL XRP ADA DOGE BNB HYPE FARTCOIN".split()
SIZES = [1_000, 10_000, 50_000, 250_000]
N_SNAP, SNAP_GAP = 12, 20.0
MIN_GAP = 0.26  # seconds between requests to one host (< 4 a second)
TEXT_CHECKED = "2026-12-26"

FAPI = "https://fapi.binance.com"
SAPI = "https://api.binance.com"
BBAPI = "https://api.bybit.com"
OKAPI = "https://www.okx.com"
HLAPI = "https://api.hyperliquid.xyz/info"
BRACKETS = "https://www.binance.com/bapi/futures/v1/friendly/future/common/brackets"

# --------------------------------------------------------------------------- http


class Stopped(RuntimeError):
    """The venue told us to stop (rate limit / ban). No further calls to it."""


class Http:
    def __init__(self) -> None:
        self.s = threading.local()
        self.locks: dict[str, threading.Lock] = {}
        self.next_at: dict[str, float] = {}
        self.dead: dict[str, str] = {}
        self.guard = threading.Lock()

    def _session(self) -> requests.Session:
        if not hasattr(self.s, "v"):
            self.s.v = requests.Session()
            self.s.v.headers["User-Agent"] = "market-data-client/1.0"
        return self.s.v

    def call(self, url: str, body: dict | None = None, params: dict | None = None):
        host = urlsplit(url).netloc
        family = "binance" if host.endswith("binance.com") else host
        with self.guard:
            lock = self.locks.setdefault(host, threading.Lock())
        err = ""
        for attempt in range(4):
            if family in self.dead:
                raise Stopped(f"{family}: {self.dead[family]}")
            with lock:
                wait = self.next_at.get(host, 0) - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                self.next_at[host] = time.monotonic() + MIN_GAP
            try:
                if body is None:
                    r = self._session().get(url, params=params, timeout=20)
                else:
                    r = self._session().post(url, json=body, timeout=20)
            except requests.RequestException as e:
                err = repr(e)[:160]
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (418, 429) or (r.status_code == 403 and family in ("binance", "api.bybit.com")):
                self.dead[family] = f"HTTP {r.status_code} at {now_iso()} on {url}"
                raise Stopped(self.dead[family])
            used = r.headers.get("X-MBX-USED-WEIGHT-1M")
            if used and int(used) > (1200 if host.startswith("fapi") else 3000):
                # the IP may be shared with other programs: stay far below the cap
                time.sleep(60 - time.time() % 60 + 1)
            if r.status_code >= 500:
                err = f"HTTP {r.status_code}"
                time.sleep(2 ** attempt)
                continue
            data = r.json()
            if r.status_code >= 400 and not (isinstance(data, dict) and data.get("code") == -1121):
                raise RuntimeError(f"HTTP {r.status_code} {url}: {str(data)[:160]}")
            return data
        raise RuntimeError(f"gave up on {url}: {err}")


HTTP = Http()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = f"{now_iso()} {msg}"
    print(line, flush=True)
    with open(SCRATCH / "progress.log", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def f(x) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def sig(x: float | None, n: int = 10) -> float | None:
    return None if x is None else float(f"{x:.{n}g}")


def min_order_usd(price: float, step: float, min_qty: float, min_notional: float) -> float:
    qty = max(min_qty or 0.0, (min_notional or 0.0) / price, step)
    return round(math.ceil(qty / step - 1e-9) * step * price, 4)


def finish(rec: dict) -> dict:
    """Derived fields shared by every listed market record."""
    px, tick = rec.get("price"), rec.get("tick_size")
    if px and tick:
        rec["tick_bps"] = round(tick / px * 1e4, 4)
    if px and rec.get("qty_step"):
        rec["min_order_usd"] = min_order_usd(px, rec["qty_step"], rec.get("min_qty") or 0.0,
                                             rec.get("min_notional_usd") or 0.0)
    for k, v in rec.items():
        if isinstance(v, float):
            rec[k] = sig(v)
    return rec


NOT_LISTED = {"listed": False}

# --------------------------------------------------------------------------- instruments


def binance() -> tuple[dict, dict]:
    info = HTTP.call(f"{FAPI}/fapi/v1/exchangeInfo")
    syms = {s["symbol"]: s for s in info["symbols"]}
    fund = {d["symbol"]: d for d in HTTP.call(f"{FAPI}/fapi/v1/fundingInfo")}
    lev: dict[str, list] = {}
    try:  # undocumented but public website endpoint: the keyed API is the only documented source
        br = HTTP.call(BRACKETS, body={})
        lev = {b["symbol"]: b["riskBrackets"] for b in br["data"]["brackets"]}
    except Exception as e:  # noqa: BLE001
        log(f"binance leverage brackets unavailable: {e!r}"[:200])
    perp, spot = {}, {}
    for c in COINS:
        sym = c + "USDT"
        s = syms.get(sym)
        if not s or s["status"] != "TRADING":
            perp[c] = dict(NOT_LISTED)
        else:
            flt = {x["filterType"]: x for x in s["filters"]}
            t = HTTP.call(f"{FAPI}/fapi/v1/ticker/24hr", params={"symbol": sym})
            p = HTTP.call(f"{FAPI}/fapi/v1/premiumIndex", params={"symbol": sym})
            oi = HTTP.call(f"{FAPI}/fapi/v1/openInterest", params={"symbol": sym})
            fi = fund.get(sym, {})
            px = f(t["lastPrice"])
            mk = flt["MARKET_LOT_SIZE"]
            br = lev.get(sym) or []
            perp[c] = finish({
                "listed": True, "symbol": sym, "price": px,
                "tick_size": f(flt["PRICE_FILTER"]["tickSize"]),
                "qty_step": f(flt["LOT_SIZE"]["stepSize"]), "min_qty": f(flt["LOT_SIZE"]["minQty"]),
                "min_notional_usd": f(flt["MIN_NOTIONAL"]["notional"]),
                "market_qty_step": f(mk["stepSize"]), "market_min_qty": f(mk["minQty"]),
                "market_max_qty": f(mk["maxQty"]), "limit_max_qty": f(flt["LOT_SIZE"]["maxQty"]),
                "funding_interval_h": fi.get("fundingIntervalHours", 8),
                "funding_cap": f(fi.get("adjustedFundingRateCap")),
                "funding_floor": f(fi.get("adjustedFundingRateFloor")),
                "funding_rate_last": f(p["lastFundingRate"]),
                "max_leverage": max((b["maxOpenPosLeverage"] for b in br), default=None),
                "max_leverage_first_bracket_usd": br[0]["bracketNotionalCap"] if br else None,
                "volume_24h_usd": f(t["quoteVolume"]),
                "open_interest_usd": f(oi["openInterest"]) * f(p["markPrice"]),
            })
        j = HTTP.call(f"{SAPI}/api/v3/exchangeInfo", params={"symbol": sym})
        s = (j.get("symbols") or [None])[0]
        if not s or s["status"] != "TRADING":
            spot[c] = dict(NOT_LISTED)
            continue
        flt = {x["filterType"]: x for x in s["filters"]}
        t = HTTP.call(f"{SAPI}/api/v3/ticker/24hr", params={"symbol": sym})
        nt = flt.get("NOTIONAL") or flt.get("MIN_NOTIONAL") or {}
        spot[c] = finish({
            "listed": True, "symbol": sym, "price": f(t["lastPrice"]),
            "tick_size": f(flt["PRICE_FILTER"]["tickSize"]),
            "qty_step": f(flt["LOT_SIZE"]["stepSize"]), "min_qty": f(flt["LOT_SIZE"]["minQty"]),
            "min_notional_usd": f(nt.get("minNotional")),
            "market_max_qty": f(flt.get("MARKET_LOT_SIZE", {}).get("maxQty")),
            "volume_24h_usd": f(t["quoteVolume"]),
        })
    extra = {"request_limits_futures": info.get("rateLimits")}
    return perp, {"spot": spot, **extra}


def bybit() -> tuple[dict, dict]:
    def get(path, **params):
        j = HTTP.call(f"{BBAPI}{path}", params=params)
        if j.get("retCode") == 10006:
            raise RuntimeError("bybit: too many visits")
        lst = (j.get("result") or {}).get("list") or []
        return lst[0] if lst else None

    perp, spot = {}, {}
    for c in COINS:
        sym = c + "USDT"
        i = get("/v5/market/instruments-info", category="linear", symbol=sym)
        if not i or i["status"] != "Trading":
            perp[c] = dict(NOT_LISTED)
        else:
            t = get("/v5/market/tickers", category="linear", symbol=sym)
            lot = i["lotSizeFilter"]
            perp[c] = finish({
                "listed": True, "symbol": sym, "price": f(t["lastPrice"]),
                "tick_size": f(i["priceFilter"]["tickSize"]),
                "qty_step": f(lot["qtyStep"]), "min_qty": f(lot["minOrderQty"]),
                "min_notional_usd": f(lot.get("minNotionalValue")),
                "market_max_qty": f(lot.get("maxMktOrderQty")), "limit_max_qty": f(lot.get("maxOrderQty")),
                "funding_interval_h": int(i["fundingInterval"]) / 60,
                "funding_cap": f(i.get("upperFundingRate")), "funding_floor": f(i.get("lowerFundingRate")),
                "funding_rate_current": f(t.get("fundingRate")),
                "max_leverage": f(i["leverageFilter"]["maxLeverage"]),
                "volume_24h_usd": f(t["turnover24h"]), "open_interest_usd": f(t.get("openInterestValue")),
            })
        i = get("/v5/market/instruments-info", category="spot", symbol=sym)
        if not i or i["status"] != "Trading":
            spot[c] = dict(NOT_LISTED)
            continue
        t = get("/v5/market/tickers", category="spot", symbol=sym)
        lot = i["lotSizeFilter"]
        spot[c] = finish({
            "listed": True, "symbol": sym, "price": f(t["lastPrice"]),
            "tick_size": f(i["priceFilter"]["tickSize"]),
            "qty_step": f(lot["basePrecision"]), "min_qty": f(lot.get("minOrderQty")),
            "min_notional_usd": f(lot.get("minOrderAmt")),
            "market_max_qty": f(lot.get("maxMarketOrderQty")),
            "volume_24h_usd": f(t["turnover24h"]),
        })
    return perp, {"spot": spot}


def okx() -> tuple[dict, dict]:
    def get(path, **params):
        j = HTTP.call(f"{OKAPI}{path}", params=params)
        if j.get("code") != "0":
            raise RuntimeError(f"okx {path}: {j.get('code')} {j.get('msg')}")
        return j["data"]

    swaps = {d["instId"]: d for d in get("/api/v5/public/instruments", instType="SWAP")}
    spots = {d["instId"]: d for d in get("/api/v5/public/instruments", instType="SPOT")}
    tk = {d["instId"]: d for d in get("/api/v5/market/tickers", instType="SWAP")}
    tks = {d["instId"]: d for d in get("/api/v5/market/tickers", instType="SPOT")}
    ois = {d["instId"]: d for d in get("/api/v5/public/open-interest", instType="SWAP")}
    perp, spot = {}, {}
    for c in COINS:
        iid = f"{c}-USDT-SWAP"
        i = swaps.get(iid)
        if not i or i["state"] != "live":
            perp[c] = dict(NOT_LISTED)
        else:
            fr = get("/api/v5/public/funding-rate", instId=iid)[0]
            t = tk[iid]
            cv = f(i["ctVal"]) * f(i.get("ctMult") or 1)
            px = f(t["last"])
            perp[c] = finish({
                "listed": True, "symbol": iid, "price": px, "tick_size": f(i["tickSz"]),
                "contract_value_coin": cv,
                "qty_step": f(i["lotSz"]) * cv, "min_qty": f(i["minSz"]) * cv, "min_notional_usd": 0.0,
                "market_max_qty": f(i.get("maxMktSz")) * cv, "limit_max_qty": f(i.get("maxLmtSz")) * cv,
                "funding_interval_h": (int(fr["nextFundingTime"]) - int(fr["fundingTime"])) / 3_600_000,
                "funding_cap": f(fr.get("maxFundingRate")), "funding_floor": f(fr.get("minFundingRate")),
                "funding_rate_current": f(fr.get("fundingRate")),
                "max_leverage": f(i["lever"]),
                "volume_24h_usd": f(t["volCcy24h"]) * px,  # volCcy24h is in coins for swaps
                "open_interest_usd": f(ois.get(iid, {}).get("oiUsd")),
            })
        sid = f"{c}-USDT"
        i = spots.get(sid)
        if not i or i["state"] != "live":
            spot[c] = dict(NOT_LISTED)
            continue
        t = tks[sid]
        spot[c] = finish({
            "listed": True, "symbol": sid, "price": f(t["last"]), "tick_size": f(i["tickSz"]),
            "qty_step": f(i["lotSz"]), "min_qty": f(i["minSz"]), "min_notional_usd": 0.0,
            "volume_24h_usd": f(t["volCcy24h"]),
        })
    return perp, {"spot": spot}


# Hyperliquid spot tokens that stand for one of the coins. XRP exists only as the FXRP wrapper.
# BNB0 / BNB1 are left out (no documented link to BNB, prices off the BNB market).
HL_SPOT = {"BTC": "UBTC", "ETH": "UETH", "SOL": "USOL", "XRP": "FXRP", "ADA": "UADA", "DOGE": "UDOGE",
           "BNB": None, "HYPE": "HYPE", "FARTCOIN": "UFART"}


def hl_tick(px: float, sz_dec: int, max_dec: int) -> float:
    """5 significant figures, at most (max_dec - szDecimals) decimals, integers always allowed."""
    return max(10.0 ** -(max_dec - sz_dec), min(1.0, 10.0 ** (math.floor(math.log10(px)) - 4)))


def hyperliquid() -> tuple[dict, dict]:
    meta, ctxs = HTTP.call(HLAPI, body={"type": "metaAndAssetCtxs"})
    uni = {u["name"]: (u, c) for u, c in zip(meta["universe"], ctxs)}
    smeta, sctx = HTTP.call(HLAPI, body={"type": "spotMetaAndAssetCtxs"})
    toks = {t["index"]: t for t in smeta["tokens"]}
    sctx = {x["coin"]: x for x in sctx}
    pairs = {}
    for u in smeta["universe"]:
        base, quote = (toks[i] for i in u["tokens"])
        if quote["name"] == "USDC":
            pairs[base["name"]] = (u["name"], base)
    perp, spot = {}, {}
    for c in COINS:
        item = uni.get(c)
        if not item or item[0].get("isDelisted"):
            perp[c] = dict(NOT_LISTED)
        else:
            u, x = item
            dec = int(u["szDecimals"])
            px = f(x.get("midPx")) or f(x["markPx"])
            step = 10.0 ** -dec
            perp[c] = finish({
                "listed": True, "symbol": c, "price": px, "sz_decimals": dec,
                "tick_size": hl_tick(px, dec, 6), "qty_step": step, "min_qty": step, "min_notional_usd": 10.0,
                "funding_interval_h": 1, "funding_cap": 0.005, "funding_floor": -0.005,
                "funding_rate_current": f(x["funding"]),
                "max_leverage": u["maxLeverage"],
                "volume_24h_usd": f(x["dayNtlVlm"]),
                "open_interest_usd": f(x["openInterest"]) * f(x["markPx"]),
            })
        name = HL_SPOT[c]
        if not name or name not in pairs:
            spot[c] = dict(NOT_LISTED)
            continue
        pair, base = pairs[name]
        x = sctx.get(pair, {})
        px = f(x.get("midPx")) or f(x.get("markPx"))
        dec = int(base["szDecimals"])
        step = 10.0 ** -dec
        rec = finish({
            "listed": True, "symbol": f"{name}/USDC", "api_coin": pair, "token_full_name": base.get("fullName"),
            "price": px, "sz_decimals": dec, "tick_size": hl_tick(px, dec, 8) if px else None,
            "qty_step": step, "min_qty": step, "min_notional_usd": 10.0,
            "volume_24h_usd": f(x.get("dayNtlVlm")),
        })
        ref = perp[c].get("price")
        if ref and px and abs(px / ref - 1) > 0.02:
            rec["warning"] = "price more than 2% away from the perp: may not be a 1:1 claim on the coin"
        spot[c] = rec
    return perp, {"spot": spot}


VENUES = {"binance_usdm": binance, "bybit_linear": bybit, "okx_swap": okx, "hyperliquid_perp": hyperliquid}

# --------------------------------------------------------------------------- order books


def hl_stitch(levels: list, coarse: list, ask: bool) -> list:
    """Extend a 20-level book with a price-aggregated one. Aggregated size is priced at its bucket's
    far edge, so the extension can only overstate the cost."""
    out = list(levels)
    have = sum(s for _, s in out)
    last = out[-1][0]
    total = 0.0
    for px, sz in coarse:
        total += sz
        if (px > last) if ask else (px < last):
            if total > have:
                out.append((px, total - have))
                have = total
            last = px
    return out


def notional(levels: list) -> float:
    return sum(p * s for p, s in levels)


def book(venue: str, coin: str, rec: dict) -> tuple[list, list]:
    """(bids best-first, asks best-first) as (price, size in coins)."""
    if venue == "binance_usdm":
        j = HTTP.call(f"{FAPI}/fapi/v1/depth", params={"symbol": rec["symbol"], "limit": 500})
        return ([(float(p), float(q)) for p, q in j["bids"]], [(float(p), float(q)) for p, q in j["asks"]])
    if venue == "bybit_linear":
        j = HTTP.call(f"{BBAPI}/v5/market/orderbook",
                      params={"category": "linear", "symbol": rec["symbol"], "limit": 500})["result"]
        return ([(float(p), float(q)) for p, q in j["b"]], [(float(p), float(q)) for p, q in j["a"]])
    if venue == "okx_swap":
        j = HTTP.call(f"{OKAPI}/api/v5/market/books", params={"instId": rec["symbol"], "sz": 400})["data"][0]
        cv = rec["contract_value_coin"]
        return ([(float(x[0]), float(x[1]) * cv) for x in j["bids"]],
                [(float(x[0]), float(x[1]) * cv) for x in j["asks"]])

    def hl(**agg):
        j = HTTP.call(HLAPI, body={"type": "l2Book", "coin": coin, **agg})
        return tuple([(float(x["px"]), float(x["sz"])) for x in side] for side in j["levels"])

    bids, asks = hl()
    for agg in ({"nSigFigs": 5, "mantissa": 5}, {"nSigFigs": 4}, {"nSigFigs": 3}):
        if min(notional(bids), notional(asks)) >= max(SIZES) * 1.02:
            break
        cb, ca = hl(**agg)
        bids, asks = hl_stitch(bids, cb, False), hl_stitch(asks, ca, True)
    return bids, asks


def fill_cost_bps(levels: list, usd: float, mid: float, buy: bool) -> float | None:
    spent = qty = 0.0
    for px, sz in levels:
        value = px * sz
        if spent + value >= usd:
            qty += (usd - spent) / px
            avg = usd / qty
            return (avg / mid - 1) * 1e4 if buy else (1 - avg / mid) * 1e4
        spent += value
        qty += sz
    return None  # the visible book is not deep enough


def snapshot_venue(venue: str, markets: dict, t0: float, rows: list, errors: list) -> None:
    for k in range(N_SNAP):
        wait = t0 + k * SNAP_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        for coin in COINS:
            rec = markets.get(coin) or {}
            if not rec.get("listed"):
                continue
            start = time.time()
            try:
                bids, asks = book(venue, coin, rec)
                mid = (bids[0][0] + asks[0][0]) / 2
                spread = (asks[0][0] - bids[0][0]) / mid * 1e4
                end = time.time()
                for usd in SIZES:
                    for side, lv in (("buy", asks), ("sell", bids)):
                        rows.append((venue, coin, usd, side, k, start, end,
                                     fill_cost_bps(lv, usd, mid, side == "buy"), spread))
            except Stopped as e:
                errors.append(f"{venue}: order books stopped at snapshot {k + 1}: {e}")
                return
            except Exception as e:  # noqa: BLE001
                errors.append(f"{venue} {coin} snapshot {k + 1}: {e!r}"[:200])
        log(f"{venue} snapshot {k + 1}/{N_SNAP} done")


# --------------------------------------------------------------------------- hand-checked text

FEES = {
    "binance_usdm": {
        "perp": {"maker_bps": 2.0, "taker_bps": 5.0, "url": "https://www.binance.com/en/fee/futureFee",
                 "status": "verified on the official FAQ worked example "
                           "(https://www.binance.com/en/support/faq/360033544231); the fee table itself did not render"},
        "spot": {"maker_bps": 10.0, "taker_bps": 10.0, "url": "https://www.binance.com/en/fee/schedule",
                 "status": "verified on the fee page (Regular User)"},
        "note": "Paying fees in BNB lowers them (spot -25% on the fee page; USDT-M futures -10% per search summary)."},
    "bybit_linear": {
        "perp": {"maker_bps": 2.0, "taker_bps": 5.5,
                 "url": "https://www.bybit.com/en/help-center/article/Trading-Fee-Structure",
                 "status": "verified on the fee page (VIP 0, updated 2026-12-07)"},
        "spot": {"maker_bps": 10.0, "taker_bps": 10.0,
                 "url": "https://www.bybit.com/en/help-center/article/Trading-Fee-Structure",
                 "status": "verified on the fee page (VIP 0)"},
        "note": "The page says actual rates can differ by region."},
    "okx_swap": {
        "perp": {"maker_bps": 2.0, "taker_bps": 5.0, "url": "https://www.okx.com/fees",
                 "status": "verified on OKX notice https://www.okx.com/help/important-notice-consolidation-token-pairs "
                           "(Regular, effective 2026-08-14); okx.com/fees table did not render"},
        "spot": {"maker_bps": 8.0, "taker_bps": 10.0, "url": "https://www.okx.com/fees",
                 "status": "verified on the same OKX notice"},
        "note": ""},
    "hyperliquid_perp": {
        "perp": {"maker_bps": 1.5, "taker_bps": 4.5,
                 "url": "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
                 "status": "verified on the official docs (tier 0, base rate)"},
        "spot": {"maker_bps": 4.0, "taker_bps": 7.0,
                 "url": "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
                 "status": "verified on the official docs (tier 0, base rate)"},
        "note": "HYPE staking discounts 5% to 40%."},
}

API_TEXT = {
    "binance_usdm": {
        "rate_limits": "Futures: 2400 request weight/min per IP; 300 orders/10 s and 1200 orders/min per account; "
                       "429 = back off, 418 = IP ban (2 min to 3 days). Spot: 6000 weight/min per IP.",
        "order_types": "market: type=MARKET; limit post-only: type=LIMIT timeInForce=GTX; stop-market: "
                       "type=STOP_MARKET on POST /fapi/v1/algoOrder (algoType=CONDITIONAL; rejected on /fapi/v1/order "
                       "with -4120 since 2025-12-09); reduce-only: reduceOnly=true (not in hedge mode).",
        "urls": ["https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info",
                 "https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order",
                 "https://developers.binance.com/docs/derivatives/change-log",
                 "https://fapi.binance.com/fapi/v1/exchangeInfo"]},
    "bybit_linear": {
        "rate_limits": "600 requests per 5 s per IP (403 = wait 10 min); per UID, linear: order create/amend/cancel "
                       "10/s each (spot create/cancel 20/s).",
        "order_types": "market: orderType=Market (sent as IOC with slippage protection); post-only: orderType=Limit "
                       "timeInForce=PostOnly; stop-market: orderType=Market with triggerPrice + triggerDirection; "
                       "reduce-only: reduceOnly=true.",
        "urls": ["https://bybit-exchange.github.io/docs/v5/rate-limit",
                 "https://bybit-exchange.github.io/docs/v5/order/create-order"]},
    "okx_swap": {
        "rate_limits": "Per user + instrument: place order 60 requests/2 s, place algo order 20/2 s; new+amend "
                       "1000/2 s per sub-account; public market data per IP (order book 40/2 s).",
        "order_types": "market: ordType=market; post-only: ordType=post_only; stop-market: POST "
                       "/api/v5/trade/order-algo ordType=conditional or trigger with order price -1; reduce-only: "
                       "reduceOnly=true (swaps in net mode).",
        "urls": ["https://www.okx.com/docs-v5/en/"]},
    "hyperliquid_perp": {
        "rate_limits": "1200 weight/min per IP (l2Book 2, most info 20, order action 1); per address 1 action per 1 USDC "
                       "traded since inception plus a 10,000 buffer, then 1 per 10 s; 1000 open orders by default.",
        "order_types": "market: no native type, send a limit with tif=Ioc priced through the book; post-only: "
                       "tif=Alo; stop-market: trigger order isMarket=true, tpsl=sl; reduce-only: r=true. "
                       "Minimum order $10.",
        "urls": ["https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits",
                 "https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint",
                 "https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/error-responses"]},
}

# --------------------------------------------------------------------------- main


def write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_parquet(path: Path, df: pd.DataFrame) -> None:
    tmp = path.with_suffix(".parquet.tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    markets: dict[str, dict] = {}
    extra: dict[str, dict] = {}

    def load(venue, fn):
        try:
            markets[venue], extra[venue] = fn()
            log(f"{venue} instruments done")
        except Exception as e:  # noqa: BLE001
            markets[venue] = {c: {"listed": None} for c in COINS}
            extra[venue] = {"spot": {c: {"listed": None} for c in COINS}}
            errors.append(f"{venue} instruments: {e!r}"[:300])
            log(errors[-1])

    threads = [threading.Thread(target=load, args=(v, fn), daemon=True) for v, fn in VENUES.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=300)
    if any(t.is_alive() for t in threads):
        sys.exit("instrument download did not finish in 300 s")

    rows: list = []
    t0 = time.time() + 1
    threads = [threading.Thread(target=snapshot_venue, args=(v, markets[v], t0, rows, errors), daemon=True)
               for v in VENUES]
    for t in threads:
        t.start()
    deadline = time.time() + N_SNAP * SNAP_GAP + 180
    for t in threads:
        t.join(timeout=max(1.0, deadline - time.time()))
    if any(t.is_alive() for t in threads):
        sys.exit("order-book snapshots overran their time limit")
    if not rows:
        sys.exit("no order book could be read; previous pack left untouched. " + "; ".join(errors[:5]))

    raw = pd.DataFrame(rows, columns=["venue", "coin", "order_usd", "side", "snap", "start", "end",
                                      "cost_bps", "spread_bps"])
    write_parquet(SCRATCH / "snapshots_raw.parquet", raw)
    ts = pd.Timestamp(raw["start"].min(), unit="s", tz="UTC").floor("ms")
    last = pd.Timestamp(raw["end"].max(), unit="s", tz="UTC").ceil("ms")
    avail = last + pd.Timedelta(minutes=1)

    out = []
    for (venue, coin, usd, side), g in raw.groupby(["venue", "coin", "order_usd", "side"], sort=False):
        ok = g["cost_bps"].dropna()
        out.append({
            "venue": venue, "coin": coin, "order_usd": float(usd), "side": side,
            # a median over the fillable snapshots only would be too cheap, so require most of them
            "cost_bps": float(ok.median()) if len(ok) * 2 > len(g) else float("nan"),
            "spread_bps": float(g["spread_bps"].median()),
            "n_snapshots": float(len(g)), "n_filled": float(len(ok)),
        })
    vo = {v: i for i, v in enumerate(VENUES)}
    co = {c: i for i, c in enumerate(COINS)}
    out.sort(key=lambda r: (vo[r["venue"]], co[r["coin"]], r["order_usd"], r["side"]))
    cost = pd.DataFrame(out)
    cost.insert(0, "available_at", avail)
    cost.insert(0, "ts", ts)
    for col in ("ts", "available_at"):
        cost[col] = cost[col].astype("datetime64[ns, UTC]")
    write_parquet(OUT / "cost_table.parquet", cost)

    summary = {"ts": ts, "available_at": avail}
    for v in VENUES:
        for usd in SIZES:
            sub = cost[(cost.venue == v) & (cost.order_usd == usd)]["cost_bps"].dropna()
            summary[f"{v}_cost_bps_{usd // 1000}k"] = float(statistics.median(sub)) if len(sub) else float("nan")
    summ = pd.DataFrame([summary])
    for col in ("ts", "available_at"):
        summ[col] = summ[col].astype("datetime64[ns, UTC]")
    write_parquet(OUT / "venue_costs_summary.parquet", summ)

    def nz(x):
        return None if x != x else round(float(x), 4)

    venues_json = {}
    for v in VENUES:
        coins = {}
        for c in COINS:
            sub = cost[(cost.venue == v) & (cost.coin == c)]
            bk = None
            if len(sub):
                bk = {"spread_bps": nz(sub["spread_bps"].iloc[0]),
                      "cost_bps": {str(u): {r.side: nz(r.cost_bps) for r in sub[sub.order_usd == u].itertuples()}
                                   for u in SIZES}}
            coins[c] = {"perp": markets[v][c], "spot": extra[v]["spot"][c], "perp_book": bk}
        venues_json[v] = {"fees": {**FEES[v], "checked": TEXT_CHECKED},
                          "api": {**API_TEXT[v], "checked": TEXT_CHECKED},
                          **{k: x for k, x in extra[v].items() if k != "spot"},
                          "coins": coins}
    doc = {
        "generated_at": now_iso(),
        "book_first_ts": ts.isoformat(), "book_last_ts": last.isoformat(),
        "snapshots": N_SNAP, "snapshot_gap_s": SNAP_GAP, "order_sizes_usd": SIZES,
        "conventions": "cost_bps = average fill price of a market order against the mid (half spread + walking the "
                       "book), fees NOT included; median over snapshots. min_order_usd is at the price in the record. "
                       "qty fields are in coins. funding values are fractions per funding interval. "
                       "Order books cover perpetuals only.",
        "venues": venues_json,
        "errors": errors,
    }
    write_text(OUT / "venues.json", json.dumps(doc, indent=1))

    fetched = now_iso()
    rule = ("ts = start of the first order-book snapshot; available_at = end of the LAST snapshot + 1 minute "
            "(the medians use all 12 snapshots, about 4 minutes, so ts + 1 minute would be too early).")
    base = {"freq": "event", "revisable": False, "revision_note": "live snapshot, replaced by every re-run",
            "first_ts": ts.isoformat(), "last_ts": ts.isoformat(), "fetched_at": fetched,
            "source_url": "; ".join([f"{FAPI}/fapi/v1/depth", f"{BBAPI}/v5/market/orderbook",
                                     f"{OKAPI}/api/v5/market/books", f"{HLAPI} (l2Book)"])}
    manifest = {
        "cost_table": {**base, "file": "cost_table.parquet", "rows": len(cost), "unit": "basis points",
                       "availability_rule": rule,
                       "description": "Market-order cost against mid per venue x coin x order size x side (median of "
                                      "12 snapshots), perpetuals. LOOKUP TABLE, not a time series: all rows share "
                                      "one ts by design, so ext_check reports duplicate ts for it."},
        "venue_costs_summary": {**base, "file": "venue_costs_summary.parquet", "rows": 1, "unit": "basis points",
                                "availability_rule": rule,
                                "description": "One row: per venue and order size, median cost in bps over coins "
                                               "and both sides."},
        "venues": {**base, "file": "venues.json", "rows": len(VENUES) * len(COINS), "unit": "mixed",
                   "source_url": "exchange instrument/ticker/funding endpoints; fee and API doc URLs inside the file",
                   "availability_rule": "not a time series: facts as of generated_at; usable only from then on. "
                                        f"Fee, rate-limit and order-type text was checked by hand on {TEXT_CHECKED}.",
                   "description": "Listing, tick, step, minimum order, funding, leverage, volume, open interest, "
                                  "spot listing, fees, API limits and order types, and book costs per venue x coin."},
    }
    write_text(OUT / "MANIFEST.json", json.dumps(manifest, indent=1))
    log(f"written: {len(cost)} cost rows, {int(cost.cost_bps.isna().sum())} unfilled, {len(errors)} errors")
    for e in errors[:8]:
        print("ERROR", e)


if __name__ == "__main__":
    main()
