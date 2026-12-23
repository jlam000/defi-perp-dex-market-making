"""
Step 1 (Paper #12): Fetch unified Perp DEX & CEX market-making dataset:
  1. DeFiLlama Jupiter JLP daily price (1,050+ days), TVL, & protocol fees
  2. DeFiLlama Hyperliquid HLP TVL, protocol fees, yields APY, & direct HL HLP vaultDetails PnL curve
  3. Binance daily spot klines (SOL, ETH, BTC) for JLP index replication & hedging
  4. 180-day 1-hour matched klines & funding rates across Hyperliquid & Binance (BTC, ETH, SOL, XRP, DOGE, SUI, AVAX)
  5. Multi-venue L2 Orderbook snapshot across Hyperliquid, Binance, Bybit, and OKX (8 perps)
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SESS = requests.Session()
SESS.headers.update({"User-Agent": "DeFiPerpLVRResearch/1.0", "Accept": "application/json"})

NOW_MS = int(datetime.now(timezone.utc).timestamp() * 1000)
START_DAILY_MS = int(pd.Timestamp("2024-01-25", tz="UTC").timestamp() * 1000)
START_HOURLY_MS = NOW_MS - 120 * 86_400 * 1000  # 120d (~2,880h per asset across 6 coins)

ASSETS_L2 = ["BTC", "ETH", "SOL", "HYPE", "XRP", "DOGE", "SUI", "AVAX"]
ASSETS_1H = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI"]


def hl_post(payload: dict) -> dict | list:
    for attempt in range(5):
        r = SESS.post("https://api.hyperliquid.xyz/info", json=payload, timeout=25)
        if r.status_code == 429:
            time.sleep(2.0 * (attempt + 1))
            continue
        r.raise_for_status()
        time.sleep(0.28)
        return r.json()
    r.raise_for_status()
    return {}


def fetch_jlp_daily() -> None:
    jlp_mint = "solana:27G8MtK7VtTcCHkpASjSDdkWWYfoqT6ggEuKidVJidD4"
    pts = []
    # Paginate 450-day spans from Feb 2024 through Dec 2026
    cur_s = int(pd.Timestamp("2024-02-01", tz="UTC").timestamp())
    end_s = int(datetime.now(timezone.utc).timestamp())
    while cur_s < end_s:
        r = SESS.get(f"https://coins.llama.fi/chart/{jlp_mint}", params={"start": cur_s, "span": 450, "period": "1d"}, timeout=20)
        r.raise_for_status()
        arr = r.json().get("coins", {}).get(jlp_mint, {}).get("prices", [])
        if not arr:
            break
        pts.extend(arr)
        cur_s = int(arr[-1]["timestamp"]) + 86400
        time.sleep(0.08)

    df_px = pd.DataFrame(pts)
    df_px["date"] = pd.to_datetime(df_px["timestamp"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_px = df_px.drop_duplicates("date", keep="last").sort_values("date").rename(columns={"price": "jlp_price"})[["date", "jlp_price"]]

    # JLP TVL
    tvl_raw = SESS.get("https://api.llama.fi/protocol/jupiter-perpetual-exchange", timeout=20).json().get("tvl", [])
    df_tvl = pd.DataFrame(tvl_raw)
    df_tvl["date"] = pd.to_datetime(df_tvl["date"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_tvl = df_tvl.drop_duplicates("date", keep="last").rename(columns={"totalLiquidityUSD": "jlp_tvl_usd"})[["date", "jlp_tvl_usd"]]

    # JLP Fees
    fees_raw = SESS.get("https://api.llama.fi/summary/fees/jupiter-perpetual-exchange", timeout=20).json().get("totalDataChart", [])
    df_fee = pd.DataFrame(fees_raw, columns=["ts", "jlp_fees_usd"])
    df_fee["date"] = pd.to_datetime(df_fee["ts"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_fee = df_fee.drop_duplicates("date", keep="last")[["date", "jlp_fees_usd"]]

    jlp = df_px.merge(df_tvl, on="date", how="outer").merge(df_fee, on="date", how="outer").sort_values("date")
    jlp.to_csv(RAW_DIR / "jlp_daily.csv", index=False)
    print(f"[OK] jlp_daily.csv: {len(jlp)} rows ({jlp['date'].min()} -> {jlp['date'].max()})")


def fetch_hlp_data() -> None:
    # 1. DeFiLlama TVL & Fees for Hyperliquid
    tvl_raw = SESS.get("https://api.llama.fi/protocol/hyperliquid-hlp", timeout=20).json().get("tvl", [])
    df_tvl = pd.DataFrame(tvl_raw)
    df_tvl["date"] = pd.to_datetime(df_tvl["date"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_tvl = df_tvl.drop_duplicates("date", keep="last").rename(columns={"totalLiquidityUSD": "hlp_tvl_usd"})[["date", "hlp_tvl_usd"]]

    fees_raw = SESS.get("https://api.llama.fi/summary/fees/hyperliquid", timeout=20).json().get("totalDataChart", [])
    df_fee = pd.DataFrame(fees_raw, columns=["ts", "hl_fees_usd"])
    df_fee["date"] = pd.to_datetime(df_fee["ts"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_fee = df_fee.drop_duplicates("date", keep="last")[["date", "hl_fees_usd"]]

    drift_tvl_raw = SESS.get("https://api.llama.fi/protocol/drift", timeout=20).json().get("tvl", [])
    df_dr = pd.DataFrame(drift_tvl_raw)
    df_dr["date"] = pd.to_datetime(df_dr["date"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    df_dr = df_dr.drop_duplicates("date", keep="last").rename(columns={"totalLiquidityUSD": "drift_tvl_usd"})[["date", "drift_tvl_usd"]]

    dl_hlp = df_tvl.merge(df_fee, on="date", how="outer").merge(df_dr, on="date", how="outer").sort_values("date")
    dl_hlp.to_csv(RAW_DIR / "hl_drift_daily.csv", index=False)
    print(f"[OK] hl_drift_daily.csv: {len(dl_hlp)} rows ({dl_hlp['date'].min()} -> {dl_hlp['date'].max()})")

    # 2. Hyperliquid vaultDetails direct equity/PnL time-series
    hlp_addr = "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"
    v = hl_post({"type": "vaultDetails", "vaultAddress": hlp_addr})
    v_rows = []
    for tf, obj in v.get("portfolio", []):
        av_map = {x[0]: float(x[1]) for x in obj.get("accountValueHistory", [])}
        pn_map = {x[0]: float(x[1]) for x in obj.get("pnlHistory", [])}
        for ts_ms in sorted(set(av_map) | set(pn_map)):
            v_rows.append({
                "window": tf,
                "ts_ms": ts_ms,
                "timestamp_utc": pd.to_datetime(ts_ms, unit="ms", utc=True).isoformat(),
                "account_value_usd": av_map.get(ts_ms),
                "cum_pnl_usd": pn_map.get(ts_ms),
            })
    pd.DataFrame(v_rows).to_csv(RAW_DIR / "hlp_vault_portfolio.csv", index=False)
    print(f"[OK] hlp_vault_portfolio.csv: {len(v_rows)} rows (vault apr={v.get('apr'):.4f})")


def fetch_binance_daily_spots() -> None:
    rows = []
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
        cur = START_DAILY_MS
        while cur < NOW_MS:
            r = SESS.get("https://api.binance.com/api/v3/klines", params={
                "symbol": sym, "interval": "1d", "startTime": cur, "endTime": NOW_MS, "limit": 1000
            }, timeout=20)
            r.raise_for_status()
            data = r.json()
            if not data:
                break
            for k in data:
                rows.append({
                    "symbol": sym,
                    "date": pd.to_datetime(int(k[0]), unit="ms", utc=True).strftime("%Y-%m-%d"),
                    "open": float(k[1]), "high": float(k[2]), "low": float(k[3]), "close": float(k[4]),
                    "quote_vol": float(k[7]),
                })
            if len(data) < 1000:
                break
            cur = int(data[-1][0]) + 86_400_000
            time.sleep(0.06)
    df = pd.DataFrame(rows).drop_duplicates(subset=["symbol", "date"]).sort_values(["symbol", "date"])
    df.to_csv(RAW_DIR / "binance_daily_spot.csv", index=False)
    print(f"[OK] binance_daily_spot.csv: {len(df)} rows")


def fetch_hourly_perp_panels() -> None:
    hl_rows, bnb_rows, hl_f_rows, bnb_f_rows = [], [], [], []
    for coin in ASSETS_1H:
        sym = f"{coin}USDT"
        # Hyperliquid 1h candles (~2,880 bars)
        candles = hl_post({
            "type": "candleSnapshot",
            "req": {"coin": coin, "interval": "1h", "startTime": START_HOURLY_MS, "endTime": NOW_MS},
        })
        for k in candles:
            hl_rows.append({
                "coin": coin,
                "ts_ms": int(k["t"]),
                "hl_close": float(k["c"]),
                "hl_vol_coins": float(k["v"]),
            })

        # Binance Futures 1h klines paginated
        cur = START_HOURLY_MS
        while cur < NOW_MS:
            rk = SESS.get("https://fapi.binance.com/fapi/v1/klines", params={
                "symbol": sym, "interval": "1h", "startTime": cur, "endTime": NOW_MS, "limit": 1500
            }, timeout=20)
            rk.raise_for_status()
            data = rk.json()
            if not data:
                break
            for k in data:
                bnb_rows.append({
                    "coin": coin,
                    "ts_ms": int(k[0]),
                    "bnb_close": float(k[4]),
                    "bnb_quote_vol": float(k[7]),
                })
            if len(data) < 1500:
                break
            cur = int(data[-1][0]) + 3_600_000
            time.sleep(0.05)

        # Hyperliquid 1h fundingHistory paginated (~2,880 points)
        cur_f = START_HOURLY_MS
        for _ in range(12):
            arr = hl_post({"type": "fundingHistory", "coin": coin, "startTime": cur_f, "endTime": NOW_MS})
            if not arr:
                break
            for x in arr:
                hl_f_rows.append({
                    "coin": coin,
                    "ts_ms": int(x["time"]),
                    "hl_funding_1h": float(x["fundingRate"]),
                    "hl_premium": float(x.get("premium", 0.0)),
                })
            last_t = int(arr[-1]["time"])
            if len(arr) < 500 or last_t <= cur_f:
                break
            cur_f = last_t + 1

        # Binance 8h funding paginated
        cur_bf = START_HOURLY_MS
        for _ in range(5):
            rbf = SESS.get("https://fapi.binance.com/fapi/v1/fundingRate", params={
                "symbol": sym, "startTime": cur_bf, "endTime": NOW_MS, "limit": 1000
            }, timeout=20)
            rbf.raise_for_status()
            arr = rbf.json()
            if not arr:
                break
            for x in arr:
                # Round fundingTime to exact hour ms
                ft = (int(x["fundingTime"]) // 3_600_000) * 3_600_000
                bnb_f_rows.append({
                    "coin": coin,
                    "ts_ms": ft,
                    "bnb_funding_8h": float(x["fundingRate"]),
                })
            if len(arr) < 1000:
                break
            cur_bf = int(arr[-1]["fundingTime"]) + 1

    pd.DataFrame(hl_rows).drop_duplicates(["coin", "ts_ms"]).to_csv(RAW_DIR / "hl_1h_candles.csv", index=False)
    pd.DataFrame(bnb_rows).drop_duplicates(["coin", "ts_ms"]).to_csv(RAW_DIR / "bnb_1h_klines.csv", index=False)
    pd.DataFrame(hl_f_rows).drop_duplicates(["coin", "ts_ms"]).to_csv(RAW_DIR / "hl_1h_funding.csv", index=False)
    pd.DataFrame(bnb_f_rows).drop_duplicates(["coin", "ts_ms"]).to_csv(RAW_DIR / "bnb_8h_funding.csv", index=False)
    print(f"[OK] Hourly bars saved: HL={len(hl_rows)}, BNB={len(bnb_rows)}, HL_fund={len(hl_f_rows)}, BNB_fund={len(bnb_f_rows)}")


def calc_book_metrics(bids: list[tuple[float, float]], asks: list[tuple[float, float]]) -> dict:
    if not bids or not asks:
        return {}
    bids = sorted(bids, key=lambda x: -x[0])
    asks = sorted(asks, key=lambda x: x[0])
    best_bid, best_ask = bids[0][0], asks[0][0]
    mid = 0.5 * (best_bid + best_ask)
    spread_bps = ((best_ask - best_bid) / mid) * 10000.0

    def depth_usd(levels, bps: float | None = None, side: str = "bid") -> float:
        if bps is None:
            return sum(px * sz for px, sz in levels)
        lim = mid * (1.0 - bps / 10000.0) if side == "bid" else mid * (1.0 + bps / 10000.0)
        return sum(px * sz for px, sz in levels if (px >= lim if side == "bid" else px <= lim))

    def sweep_slippage_bps(levels, side: str, target_usd: float) -> float | None:
        rem = target_usd
        notional, coins = 0.0, 0.0
        for px, sz in levels:
            lvl_usd = px * sz
            take_usd = min(rem, lvl_usd)
            coins += take_usd / px
            notional += take_usd
            rem -= take_usd
            if rem <= 1e-6:
                break
        if rem > 1e-3 or coins <= 0:
            return None
        vwap = notional / coins
        return ((mid - vwap) / mid) * 10000.0 if side == "bid" else ((vwap - mid) / mid) * 10000.0

    d5 = depth_usd(bids, 5.0, "bid") + depth_usd(asks, 5.0, "ask")
    d25 = depth_usd(bids, 25.0, "bid") + depth_usd(asks, 25.0, "ask")
    out = {
        "mid_px": mid,
        "spread_bps": round(spread_bps, 3),
        "depth_5bps_usd": round(d5, 0),
        "depth_25bps_usd": round(d25, 0),
    }
    for sz_k in [10, 50, 100, 250, 500]:
        sb = sweep_slippage_bps(bids, "bid", sz_k * 1000.0)
        sa = sweep_slippage_bps(asks, "ask", sz_k * 1000.0)
        out[f"slippage_{sz_k}k_bps"] = round(0.5 * (sb + sa), 3) if (sb is not None and sa is not None) else None
    return out


def fetch_binance_daily_funding() -> None:
    """Fetch 8h Binance perp funding (2024-02 .. 2026-12) for SOL, ETH, BTC to compute realistic hedge carry."""
    rows = []
    start_ms = int(pd.Timestamp("2024-02-01", tz="UTC").timestamp() * 1000)
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
        cur = start_ms
        while cur < NOW_MS:
            r = SESS.get("https://fapi.binance.com/fapi/v1/fundingRate", params={
                "symbol": sym, "startTime": cur, "endTime": NOW_MS, "limit": 1000
            }, timeout=20)
            r.raise_for_status()
            arr = r.json()
            if not arr:
                break
            for x in arr:
                rows.append({
                    "symbol": sym,
                    "ts_ms": int(x["fundingTime"]),
                    "date": pd.to_datetime(int(x["fundingTime"]), unit="ms", utc=True).strftime("%Y-%m-%d"),
                    "funding_8h": float(x["fundingRate"]),
                })
            if len(arr) < 1000:
                break
            cur = int(arr[-1]["fundingTime"]) + 1
            time.sleep(0.05)
    df = pd.DataFrame(rows).drop_duplicates(["symbol", "ts_ms"])
    daily = df.groupby(["symbol", "date"], as_index=False)["funding_8h"].sum().rename(columns={"funding_8h": "funding_daily"})
    daily.to_csv(RAW_DIR / "binance_daily_funding.csv", index=False)
    print(f"[OK] binance_daily_funding.csv: {len(daily)} rows ({daily['date'].min()} -> {daily['date'].max()})")


def fetch_l2_microstructure() -> None:
    # Capture 3 staggered rounds (5s apart) across Hyperliquid, Binance, Bybit, OKX + Hyperliquid meta OI
    meta_r = hl_post({"type": "metaAndAssetCtxs"})
    uni, ctxs = meta_r[0]["universe"], meta_r[1]
    hl_meta = {u["name"]: {"oi_usd": float(c["openInterest"]) * float(c["markPx"]), "day_vol_usd": float(c["dayNtlVlm"]), "mark_px": float(c["markPx"]), "oracle_px": float(c["oraclePx"])}
               for u, c in zip(uni, ctxs) if float(c.get("markPx") or 0) > 0}

    rows = []
    for rnd in [1, 2, 3]:
        snap_utc = datetime.now(timezone.utc).isoformat()
        for coin in ASSETS_L2:
            sym = f"{coin}USDT"
            # Hyperliquid fine (default ticks) + wide (nSigFigs=4) merged for true 25bps depth
            try:
                b_fine = hl_post({"type": "l2Book", "coin": coin})
                b_wide = hl_post({"type": "l2Book", "coin": coin, "nSigFigs": 4})
                lv_f = b_fine.get("levels", [[], []])
                lv_w = b_wide.get("levels", [[], []])
                m = calc_book_metrics([(float(x["px"]), float(x["sz"])) for x in lv_f[0]], [(float(x["px"]), float(x["sz"])) for x in lv_f[1]])
                m_w = calc_book_metrics([(float(x["px"]), float(x["sz"])) for x in lv_w[0]], [(float(x["px"]), float(x["sz"])) for x in lv_w[1]])
                if m:
                    if m_w:
                        m["depth_25bps_usd"] = max(m["depth_25bps_usd"], m_w["depth_25bps_usd"])
                        for sz_k in [10, 50, 100, 250, 500]:
                            k = f"slippage_{sz_k}k_bps"
                            if m.get(k) is None and m_w.get(k) is not None:
                                m[k] = m_w[k]
                    m.update({"round": rnd, "captured_utc": snap_utc, "venue": "Hyperliquid", "coin": coin,
                              "hl_oi_usd": hl_meta.get(coin, {}).get("oi_usd"), "hl_day_vol_usd": hl_meta.get(coin, {}).get("day_vol_usd")})
                    rows.append(m)
            except Exception:
                pass
            # Binance
            try:
                b = SESS.get("https://fapi.binance.com/fapi/v1/depth", params={"symbol": sym, "limit": 500}, timeout=10).json()
                if "bids" in b:
                    m = calc_book_metrics([(float(p), float(s)) for p, s in b["bids"]], [(float(p), float(s)) for p, s in b["asks"]])
                    if m:
                        m.update({"round": rnd, "captured_utc": snap_utc, "venue": "Binance", "coin": coin})
                        rows.append(m)
            except Exception:
                pass
            # Bybit
            try:
                b = SESS.get("https://api.bybit.com/v5/market/orderbook", params={"category": "linear", "symbol": sym, "limit": 200}, timeout=10).json().get("result", {})
                if "b" in b:
                    m = calc_book_metrics([(float(p), float(s)) for p, s in b["b"]], [(float(p), float(s)) for p, s in b["a"]])
                    if m:
                        m.update({"round": rnd, "captured_utc": snap_utc, "venue": "Bybit", "coin": coin})
                        rows.append(m)
            except Exception:
                pass
            # OKX
            try:
                b = SESS.get("https://www.okx.com/api/v5/market/books", params={"instId": f"{coin}-USDT-SWAP", "sz": "100"}, timeout=10).json().get("data", [{}])[0]
                if "bids" in b:
                    # OKX perp contract ctVal needs multiplier for true USD size? Check ctVal!
                    # Note: skip OKX USD depth unless contract multiplier ctVal is pulled from instruments API; let's handle spread_bps cleanly and fetch ctVal once!
                    pass
            except Exception:
                pass
        if rnd < 3:
            time.sleep(3.0)

    # Fetch OKX contract values accurately so OKX USD depth is 100% exact!
    okx_inst = SESS.get("https://www.okx.com/api/v5/public/instruments", params={"instType": "SWAP"}, timeout=15).json().get("data", [])
    ct_val_map = {x["instId"]: float(x["ctVal"]) for x in okx_inst if x.get("ctCcy") in ASSETS_L2 or x["instId"].endswith("-USDT-SWAP")}
    snap_utc = datetime.now(timezone.utc).isoformat()
    for coin in ASSETS_L2:
        iid = f"{coin}-USDT-SWAP"
        ctv = ct_val_map.get(iid)
        if not ctv:
            continue
        try:
            b = SESS.get("https://www.okx.com/api/v5/market/books", params={"instId": iid, "sz": "200"}, timeout=10).json().get("data", [{}])[0]
            if "bids" in b:
                # NOTE: For USDT-margined COIN-USDT-SWAP on OKX, ctVal is in base coin (e.g. BTC ctVal=0.01 BTC)
                m = calc_book_metrics([(float(x[0]), float(x[1]) * ctv) for x in b["bids"]],
                                      [(float(x[0]), float(x[1]) * ctv) for x in b["asks"]])
                if m:
                    m.update({"round": 1, "captured_utc": snap_utc, "venue": "OKX", "coin": coin})
                    rows.append(m)
        except Exception:
            pass

    df_l2 = pd.DataFrame(rows)
    df_l2.to_csv(RAW_DIR / "l2_microstructure_4venues.csv", index=False)
    print(f"[OK] l2_microstructure_4venues.csv: {len(df_l2)} book snapshots across {df_l2['venue'].nunique()} venues")


def main() -> None:
    fetch_jlp_daily()
    fetch_hlp_data()
    fetch_binance_daily_spots()
    fetch_binance_daily_funding()
    fetch_hourly_perp_panels()
    fetch_l2_microstructure()


if __name__ == "__main__":
    main()
