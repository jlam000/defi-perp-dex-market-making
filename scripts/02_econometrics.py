"""
Step 2 (Paper #12): Econometric evaluation of Oracle Pools (Jupiter JLP),
CLOB Vaults (Hyperliquid HLP), 120-day 1h cross-venue basis reversion,
and live 4-venue L2 orderbook liquidity.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
PROC_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)


def analyze_jlp_and_hlp() -> None:
    jlp = pd.read_csv(RAW_DIR / "jlp_daily.csv")
    spot = pd.read_csv(RAW_DIR / "binance_daily_spot.csv")
    hl_dl = pd.read_csv(RAW_DIR / "hl_drift_daily.csv")
    hlp_v = pd.read_csv(RAW_DIR / "hlp_vault_portfolio.csv")

    px_p = spot.pivot(index="date", columns="symbol", values="close").rename(
        columns={"BTCUSDT": "btc_close", "ETHUSDT": "eth_close", "SOLUSDT": "sol_close"}
    )
    df = jlp.set_index("date").join(px_p).join(hl_dl.set_index("date")).sort_index()
    df = df.loc[df.index <= "2026-12-21"].copy()
    for c in ["jlp_price", "btc_close", "eth_close", "sol_close", "jlp_tvl_usd"]:
        df[c] = df[c].ffill()

    df["r_jlp"] = df["jlp_price"].pct_change()
    for a in ["btc", "eth", "sol"]:
        df[f"r_{a}"] = df[f"{a}_close"].pct_change()

    df["jlp_fee_ann_pct"] = (0.75 * df["jlp_fees_usd"] / df["jlp_tvl_usd"].shift(1)) * 365.0 * 100.0
    df.to_csv(PROC_DIR / "jlp_hlp_daily_panel.csv")

    # ------------------------------------------------------------------
    # Weekly non-overlapping resampling (W-SUN) eliminates DeFiLlama daily clock mismatch
    # ------------------------------------------------------------------
    d_dt = df.copy()
    d_dt.index = pd.to_datetime(d_dt.index)
    w = pd.DataFrame({
        "jlp": d_dt["jlp_price"].resample("W-SUN").last(),
        "sol": d_dt["sol_close"].resample("W-SUN").last(),
        "eth": d_dt["eth_close"].resample("W-SUN").last(),
        "btc": d_dt["btc_close"].resample("W-SUN").last(),
        "tvl_start": d_dt["jlp_tvl_usd"].resample("W-SUN").first(),
        "fees_sum": d_dt["jlp_fees_usd"].resample("W-SUN").sum(),
    }).dropna()
    for a in ["jlp", "sol", "eth", "btc"]:
        w[f"r_{a}"] = w[a].pct_change()
    w["fee_yield_w_pct"] = (0.75 * w["fees_sum"] / w["tvl_start"].shift(1)) * 100.0
    w["sol_rvar_w_pct"] = ((d_dt["r_sol"] ** 2).resample("W-SUN").sum()) * 100.0
    w = w.dropna().copy()

    # Model 1: Weekly Index Replication (HAC)
    m1 = sm.OLS(w["r_jlp"], sm.add_constant(w[["r_sol", "r_eth", "r_btc"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    w["r_basket"] = w[["r_sol", "r_eth", "r_btc"]] @ m1.params[["r_sol", "r_eth", "r_btc"]]
    w["r_jlp_hedged"] = w["r_jlp"] - w["r_basket"]
    w["hedged_w_pct"] = w["r_jlp_hedged"] * 100.0
    w["net_lvr_leak_w_pct"] = w["hedged_w_pct"] - w["fee_yield_w_pct"]
    w.to_csv(PROC_DIR / "jlp_weekly_panel.csv")

    # Model 2: Weekly Hedged Alpha vs Fee Accrual & Realized Jump Variance
    m2 = sm.OLS(w["hedged_w_pct"], sm.add_constant(w[["fee_yield_w_pct", "sol_rvar_w_pct"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 3})

    # Model 3: Daily Fee Accrual Surge vs Volatility (JLP Fee APY ~ |SOL return|)
    f = df.dropna(subset=["jlp_fee_ann_pct", "r_sol"]).copy()
    f["sol_abs_pct"] = f["r_sol"].abs() * 100.0
    m3 = sm.OLS(f["jlp_fee_ann_pct"], sm.add_constant(f["sol_abs_pct"])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})

    reg_rows = []
    for m_name, mod in [
        ("Model 1: Weekly JLP Index Replication", m1),
        ("Model 2: Weekly Hedged JLP (%) ~ Fee Yield + Jump Var", m2),
        ("Model 3: Daily JLP Fee APY (%) ~ |SOL Daily Ret (%)|", m3),
    ]:
        for var in mod.params.index:
            reg_rows.append({
                "model": m_name,
                "variable": var,
                "coef": round(float(mod.params[var]), 4),
                "se_hac": round(float(mod.bse[var]), 4),
                "t_hac": round(float(mod.tvalues[var]), 2),
                "p_hac": round(float(mod.pvalues[var]), 4),
                "n": int(mod.nobs),
                "r2": round(float(mod.rsquared), 4),
            })
    t1 = pd.DataFrame(reg_rows)
    t1.to_csv(TAB_DIR / "table1_jlp_lvr_regressions.csv", index=False)

    # ------------------------------------------------------------------
    # Table 2: Annual JLP (Unhedged vs Weekly-Hedged) vs Hyperliquid HLP
    # ------------------------------------------------------------------
    w["year"] = w.index.strftime("%Y")
    f_yr = df.copy()
    f_yr["year"] = f_yr.index.str[:4]
    dl_hl = hl_dl.dropna(subset=["hl_fees_usd", "hlp_tvl_usd"]).copy()
    dl_hl["year"] = dl_hl["date"].str[:4]

    hlp_all = hlp_v[hlp_v["window"] == "allTime"].sort_values("ts_ms")

    era_rows = []
    for yr in ["2024", "2025", "2026"]:
        wy = w[w["year"] == yr]
        fy = f_yr[f_yr["year"] == yr]
        hy = dl_hl[dl_hl["year"] == yr]
        ann_w = 52.0

        def w_cagr(s):
            return round(float((((1.0 + s).cumprod().iloc[-1]) ** (ann_w / len(s)) - 1.0) * 100.0), 2) if len(s) > 4 else np.nan
        def w_sr(s):
            return round(float((s.mean() / s.std(ddof=1)) * np.sqrt(ann_w)), 2) if len(s) > 4 and s.std(ddof=1) > 0 else np.nan
        def w_mdd(s):
            c = (1.0 + s).cumprod()
            return round(float((c / c.cummax() - 1.0).min() * 100.0), 2) if len(s) > 2 else np.nan

        era_rows.append({
            "year": yr,
            "weeks": len(wy),
            "jlp_mean_tvl_M": round(float(fy["jlp_tvl_usd"].mean() / 1e6), 1),
            "jlp_gross_fee_ann_pct": round(float(fy["jlp_fee_ann_pct"].mean()), 2),
            "jlp_unhedged_cagr_pct": w_cagr(wy["r_jlp"]),
            "jlp_unhedged_sharpe": w_sr(wy["r_jlp"]),
            "jlp_unhedged_mdd_pct": w_mdd(wy["r_jlp"]),
            "jlp_hedged_cagr_pct": w_cagr(wy["r_jlp_hedged"]),
            "jlp_hedged_sharpe": w_sr(wy["r_jlp_hedged"]),
            "jlp_hedged_mdd_pct": w_mdd(wy["r_jlp_hedged"]),
            "hlp_mean_tvl_M": round(float(hy["hlp_tvl_usd"].mean() / 1e6), 1) if len(hy) else np.nan,
            "hl_mean_daily_fees_k": round(float(hy["hl_fees_usd"].mean() / 1e3), 1) if len(hy) else np.nan,
        })
    t2 = pd.DataFrame(era_rows)
    t2.to_csv(TAB_DIR / "table2_vault_era_comparison.csv", index=False)

    print("=== TABLE 1: JLP WEEKLY REPLICATION, LVR & FEE-VOLATILITY REGRESSIONS ===")
    print(t1.to_string(index=False))
    print("\n=== TABLE 2: ANNUAL VAULT SCALING & HEDGED VS UNHEDGED PERFORMANCE ===")
    print(t2.to_string(index=False))
    print(f"HLP Cumulative All-Time PnL: ${hlp_all['cum_pnl_usd'].iloc[-1]/1e6:.2f}M | Current Equity: ${hlp_all['account_value_usd'].iloc[-1]/1e6:.2f}M")


def analyze_1h_basis_and_funding() -> None:
    hl_c = pd.read_csv(RAW_DIR / "hl_1h_candles.csv")
    bnb_c = pd.read_csv(RAW_DIR / "bnb_1h_klines.csv")
    hl_f = pd.read_csv(RAW_DIR / "hl_1h_funding.csv")
    bnb_f = pd.read_csv(RAW_DIR / "bnb_8h_funding.csv")

    m_px = hl_c.merge(bnb_c, on=["coin", "ts_ms"], how="inner").sort_values(["coin", "ts_ms"])
    m_px["lp_hl"] = np.log(m_px["hl_close"])
    m_px["lp_bnb"] = np.log(m_px["bnb_close"])
    m_px["spread_log_bps"] = (m_px["lp_hl"] - m_px["lp_bnb"]) * 10000.0
    m_px["r_hl_1h"] = m_px.groupby("coin")["lp_hl"].diff()
    m_px["r_bnb_1h"] = m_px.groupby("coin")["lp_bnb"].diff()

    hl_f = hl_f.sort_values(["coin", "ts_ms"])
    hl_f["hl_fund_8h_eq"] = hl_f.groupby("coin")["hl_funding_1h"].rolling(8).sum().reset_index(level=0, drop=True)
    m_fund = bnb_f.merge(hl_f[["coin", "ts_ms", "hl_fund_8h_eq"]], on=["coin", "ts_ms"], how="inner")
    m_fund["hl_ann_pct"] = m_fund["hl_fund_8h_eq"] * 3.0 * 365.0 * 100.0
    m_fund["bnb_ann_pct"] = m_fund["bnb_funding_8h"] * 3.0 * 365.0 * 100.0
    m_fund["spread_ann_pct"] = m_fund["hl_ann_pct"] - m_fund["bnb_ann_pct"]

    rows = []
    for coin, g in m_px.groupby("coin"):
        g = g.copy()
        g["dbasis"] = g["spread_log_bps"].diff()
        g["blag"] = g["spread_log_bps"].shift(1)
        gc = g.dropna(subset=["dbasis", "blag", "r_hl_1h", "r_bnb_1h"])
        mh = sm.OLS(gc["dbasis"], sm.add_constant(gc["blag"])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        lam = float(mh.params["blag"])
        hl_h = float(-np.log(2.0) / np.log(1.0 + lam)) if -1.0 < lam < 0.0 else np.nan
        gf = m_fund[m_fund["coin"] == coin]
        rows.append({
            "coin": coin,
            "n_hours": len(gc),
            "ret_corr_1h": round(float(gc["r_hl_1h"].corr(gc["r_bnb_1h"])), 4),
            "basis_mean_bps": round(float(gc["spread_log_bps"].mean()), 2),
            "basis_std_bps": round(float(gc["spread_log_bps"].std()), 2),
            "ar1_reversion_coef": round(lam, 3),
            "ar1_t_hac": round(float(mh.tvalues["blag"]), 1),
            "half_life_hrs": round(hl_h, 2) if pd.notna(hl_h) else np.nan,
            "hl_fund_ann_pct": round(float(gf["hl_ann_pct"].mean()), 2) if len(gf) else np.nan,
            "bnb_fund_ann_pct": round(float(gf["bnb_ann_pct"].mean()), 2) if len(gf) else np.nan,
            "fund_spread_ann_pct": round(float(gf["spread_ann_pct"].mean()), 2) if len(gf) else np.nan,
            "fund_corr": round(float(gf["hl_ann_pct"].corr(gf["bnb_ann_pct"])), 3) if len(gf) else np.nan,
        })
    t3 = pd.DataFrame(rows)
    t3.to_csv(TAB_DIR / "table3_1h_basis_funding.csv", index=False)
    m_px.to_csv(PROC_DIR / "hourly_hl_bnb_panel.csv", index=False)
    m_fund.to_csv(PROC_DIR / "funding_8h_hl_bnb.csv", index=False)
    print("\n=== TABLE 3: 120-DAY 1H CROSS-VENUE BASIS REVERSION & FUNDING (HYPERLIQUID VS BINANCE) ===")
    print(t3.to_string(index=False))


def analyze_l2_microstructure() -> None:
    l2 = pd.read_csv(RAW_DIR / "l2_microstructure_4venues.csv")
    agg = l2.groupby(["coin", "venue"], as_index=False).agg(
        spread_bps=("spread_bps", "mean"),
        depth_5bps_k=("depth_5bps_usd", lambda x: x.mean() / 1e3),
        depth_25bps_k=("depth_25bps_usd", lambda x: x.mean() / 1e3),
        slip_50k_bps=("slippage_50k_bps", "mean"),
        slip_100k_bps=("slippage_100k_bps", "mean"),
        hl_oi_M=("hl_oi_usd", lambda x: x.mean() / 1e6 if x.notna().any() else np.nan),
    )
    for c in ["spread_bps", "depth_5bps_k", "depth_25bps_k", "slip_50k_bps", "slip_100k_bps", "hl_oi_M"]:
        agg[c] = agg[c].round(2)
    agg.to_csv(TAB_DIR / "table4_l2_4venue_microstructure.csv", index=False)
    print("\n=== TABLE 4: LIVE 4-VENUE L2 MICROSTRUCTURE BY VENUE (MEAN ACROSS 8 PERPS) ===")
    print(agg.groupby("venue")[["spread_bps", "depth_5bps_k", "depth_25bps_k", "slip_50k_bps", "slip_100k_bps"]].mean().round(2).to_string())


def main() -> None:
    analyze_jlp_and_hlp()
    analyze_1h_basis_and_funding()
    analyze_l2_microstructure()


if __name__ == "__main__":
    main()
