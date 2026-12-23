"""
Step 2 (Paper #12): Deepened Econometric Evaluation of Oracle Pools (Jupiter JLP),
CLOB Vaults (Hyperliquid HLP), LVR Decomposition & Funding-Adjusted Hedging,
120-Day 1h VECM Hasbrouck Information Shares & OOS Funding Arbitrage,
and Multi-Size ($10k-$500k) 4-Venue L2 Orderbook Liquidity.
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
    fund_d = pd.read_csv(RAW_DIR / "binance_daily_funding.csv")
    hl_dl = pd.read_csv(RAW_DIR / "hl_drift_daily.csv")
    hlp_v = pd.read_csv(RAW_DIR / "hlp_vault_portfolio.csv")

    px_p = spot.pivot(index="date", columns="symbol", values="close").rename(
        columns={"BTCUSDT": "btc_close", "ETHUSDT": "eth_close", "SOLUSDT": "sol_close"}
    )
    fn_p = fund_d.pivot(index="date", columns="symbol", values="funding_daily").rename(
        columns={"BTCUSDT": "fn_btc", "ETHUSDT": "fn_eth", "SOLUSDT": "fn_sol"}
    )
    df = jlp.set_index("date").join(px_p).join(fn_p).join(hl_dl.set_index("date")).sort_index()
    df = df.loc[df.index <= "2026-12-21"].copy()
    for c in ["jlp_price", "btc_close", "eth_close", "sol_close", "jlp_tvl_usd"]:
        df[c] = df[c].ffill()
    for c in ["fn_btc", "fn_eth", "fn_sol"]:
        df[c] = df[c].fillna(0.0)

    df["r_jlp"] = df["jlp_price"].pct_change()
    for a in ["btc", "eth", "sol"]:
        df[f"r_{a}"] = df[f"{a}_close"].pct_change()

    df["jlp_fee_ann_pct"] = (0.75 * df["jlp_fees_usd"] / df["jlp_tvl_usd"].shift(1)) * 365.0 * 100.0
    df.to_csv(PROC_DIR / "jlp_hlp_daily_panel.csv")

    # ------------------------------------------------------------------
    # Weekly non-overlapping resampling (W-SUN) + LVR / Carry Decomposition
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
        "fn_sol_w": d_dt["fn_sol"].resample("W-SUN").sum(),
        "fn_eth_w": d_dt["fn_eth"].resample("W-SUN").sum(),
        "fn_btc_w": d_dt["fn_btc"].resample("W-SUN").sum(),
        "btc_rvar_w": (d_dt["r_btc"] ** 2).resample("W-SUN").sum(),
        "eth_rvar_w": (d_dt["r_eth"] ** 2).resample("W-SUN").sum(),
        "sol_rvar_w": (d_dt["r_sol"] ** 2).resample("W-SUN").sum(),
        "sol_down_rvar_w": ((d_dt["r_sol"].clip(upper=0.0)) ** 2).resample("W-SUN").sum(),
    }).dropna()
    for a in ["jlp", "sol", "eth", "btc"]:
        w[f"r_{a}"] = w[a].pct_change()
    w["fee_yield_w_pct"] = (0.75 * w["fees_sum"] / w["tvl_start"].shift(1)) * 100.0
    w["sol_rvar_w_pct"] = w["sol_rvar_w"] * 100.0
    w["sol_down_rvar_w_pct"] = w["sol_down_rvar_w"] * 100.0
    w = w.dropna().copy()

    # Model 1: Weekly Index Replication (HAC)
    m1 = sm.OLS(w["r_jlp"], sm.add_constant(w[["r_sol", "r_eth", "r_btc"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    bs, be, bb = float(m1.params["r_sol"]), float(m1.params["r_eth"]), float(m1.params["r_btc"])
    w["r_basket"] = bs * w["r_sol"] + be * w["r_eth"] + bb * w["r_btc"]
    w["r_jlp_hedged"] = w["r_jlp"] - w["r_basket"]
    # Realized short-perp funding carry collected on the hedge + 5 bps weekly rebalancing friction
    w["hedge_carry_w"] = bs * w["fn_sol_w"] + be * w["fn_eth_w"] + bb * w["fn_btc_w"]
    w["r_jlp_hedged_net"] = w["r_jlp_hedged"] + w["hedge_carry_w"] - 0.0005  # +short perp funding - 5 bps rebalance cost
    w["hedged_w_pct"] = w["r_jlp_hedged"] * 100.0
    w["hedged_net_w_pct"] = w["r_jlp_hedged_net"] * 100.0
    w["net_lvr_leak_w_pct"] = w["hedged_w_pct"] - w["fee_yield_w_pct"]
    # Milionis-Moallemi-Roughgarden continuous rebalancing / oracle LVR variance term
    w["lvr_var_proxy_w_pct"] = 0.5 * (
        bs * (1.0 - bs) * w["sol_rvar_w"] + be * (1.0 - be) * w["eth_rvar_w"] + bb * (1.0 - bb) * w["btc_rvar_w"]
    ) * 100.0
    w["abs_sol_jump_pct"] = w["r_sol"].abs() * 100.0
    w["is_2026"] = (w.index >= "2026-01-01").astype(float)
    w["tvl_B"] = w["tvl_start"] / 1e9
    w.to_csv(PROC_DIR / "jlp_weekly_panel.csv")

    m2 = sm.OLS(w["hedged_w_pct"], sm.add_constant(w[["fee_yield_w_pct", "sol_rvar_w_pct"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    # Model 2B: Extended LVR + Downside Convexity + Bear-Regime Leakage Attribution
    m2b = sm.OLS(
        w["net_lvr_leak_w_pct"],
        sm.add_constant(w[["lvr_var_proxy_w_pct", "sol_down_rvar_w_pct", "abs_sol_jump_pct", "is_2026"]])
    ).fit(cov_type="HAC", cov_kwds={"maxlags": 3})

    # Model 3: Daily Fee Accrual Surge vs Volatility
    f = df.dropna(subset=["jlp_fee_ann_pct", "r_sol"]).copy()
    f["sol_abs_pct"] = f["r_sol"].abs() * 100.0
    m3 = sm.OLS(f["jlp_fee_ann_pct"], sm.add_constant(f["sol_abs_pct"])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})

    # ------------------------------------------------------------------
    # Model 4: Bi-Weekly Hyperliquid HLP Factor & Crash-Convexity Audit
    # ------------------------------------------------------------------
    hlp_all = hlp_v[hlp_v["window"] == "allTime"].sort_values("ts_ms").copy()
    hlp_all["date"] = pd.to_datetime(hlp_all["ts_ms"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    hlp_all["dpnl"] = hlp_all["cum_pnl_usd"].diff()
    hlp_all["avg_eq"] = 0.5 * (hlp_all["account_value_usd"] + hlp_all["account_value_usd"].shift(1))
    hlp_all["r_hlp_pct"] = (hlp_all["dpnl"] / hlp_all["avg_eq"]) * 100.0
    hlp_all = hlp_all.dropna(subset=["r_hlp_pct"]).copy()

    # Align spot & JLP exact same bi-weekly timestamps using Binance daily closes
    spot_p = px_p.copy()
    spot_p.index = pd.to_datetime(spot_p.index)
    jlp_s = df[["jlp_price"]].copy()
    jlp_s.index = pd.to_datetime(jlp_s.index)
    sp_merged = spot_p.join(jlp_s)

    bw_rows = []
    for idx in range(1, len(hlp_all)):
        d0 = pd.Timestamp(hlp_all["date"].iloc[idx - 1])
        d1 = pd.Timestamp(hlp_all["date"].iloc[idx])
        sub_sp = sp_merged.loc[d0:d1]
        if len(sub_sp) < 3:
            continue
        r_b = (sub_sp["btc_close"].iloc[-1] / sub_sp["btc_close"].iloc[0] - 1.0) * 100.0
        r_e = (sub_sp["eth_close"].iloc[-1] / sub_sp["eth_close"].iloc[0] - 1.0) * 100.0
        r_s = (sub_sp["sol_close"].iloc[-1] / sub_sp["sol_close"].iloc[0] - 1.0) * 100.0
        rvar_b = ((sub_sp["btc_close"].pct_change().dropna()) ** 2).sum() * 100.0
        j_sub = sub_sp["jlp_price"].dropna()
        r_jh = np.nan
        if len(j_sub) >= 2:
            r_j = (j_sub.iloc[-1] / j_sub.iloc[0] - 1.0) * 100.0
            r_jh = r_j - (bs * r_s + be * r_e + bb * r_b)
        bw_rows.append({
            "date": hlp_all["date"].iloc[idx],
            "r_hlp_pct": float(hlp_all["r_hlp_pct"].iloc[idx]),
            "r_jlp_hedged_pct": float(r_jh) if np.isfinite(r_jh) else np.nan,
            "r_btc_pct": float(r_b),
            "r_eth_pct": float(r_e),
            "r_sol_pct": float(r_s),
            "abs_btc_pct": abs(float(r_b)),
            "rvar_btc_pct": float(rvar_b),
        })
    bw = pd.DataFrame(bw_rows)
    bw_post = bw.dropna(subset=["r_btc_pct"]).copy()
    btc_q90 = float(bw_post["abs_btc_pct"].quantile(0.85))
    bw_post["is_stress"] = (bw_post["abs_btc_pct"] >= btc_q90).astype(float)
    m4 = sm.OLS(bw_post["r_hlp_pct"], sm.add_constant(bw_post[["r_btc_pct", "r_eth_pct", "r_sol_pct", "rvar_btc_pct"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})

    reg_rows = []
    for m_name, mod in [
        ("Model 1: Weekly JLP Index Replication", m1),
        ("Model 2: Weekly Hedged JLP (%) ~ Fee Yield + Jump Var", m2),
        ("Model 2B: JLP Net Leakage (%) ~ LVR + Down-Var + Jump + 2026", m2b),
        ("Model 3: Daily JLP Fee APY (%) ~ |SOL Daily Ret (%)|", m3),
        ("Model 4: Bi-Weekly HLP Return (%) ~ Spot Betas + BTC RVar", m4),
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

    # Table 2B: Stress-Regime Comparison (Calm vs Top-15% Volatility/Crash Windows: HLP vs JLP Hedged)
    bw_j = bw_post.dropna(subset=["r_jlp_hedged_pct"]).copy()
    q85_j = float(bw_j["abs_btc_pct"].quantile(0.85))
    t2b_rows = []
    for lbl, msk in [("Calm Bi-Weekly Regimes (<85th pctile |BTC|)", bw_j["abs_btc_pct"] < q85_j),
                     ("Stress / Crash Regimes (Top 15% |BTC| Moves)", bw_j["abs_btc_pct"] >= q85_j),
                     ("All Overlapping Bi-Weekly Windows (2024-2026)", pd.Series(True, index=bw_j.index))]:
        s = bw_j[msk]
        t2b_rows.append({
            "regime": lbl,
            "n_periods": len(s),
            "mean_abs_btc_pct": round(float(s["abs_btc_pct"].mean()), 2),
            "hlp_mean_2wk_pct": round(float(s["r_hlp_pct"].mean()), 3),
            "hlp_ann_pct": round(float(s["r_hlp_pct"].mean() * 26.0), 2),
            "hlp_win_rate_pct": round(float((s["r_hlp_pct"] > 0).mean() * 100.0), 1),
            "jlp_hedged_mean_2wk_pct": round(float(s["r_jlp_hedged_pct"].mean()), 3),
            "jlp_hedged_ann_pct": round(float(s["r_jlp_hedged_pct"].mean() * 26.0), 2),
            "jlp_hedged_win_rate_pct": round(float((s["r_jlp_hedged_pct"] > 0).mean() * 100.0), 1),
        })
    t2b = pd.DataFrame(t2b_rows)
    t2b.to_csv(TAB_DIR / "table2b_hlp_vs_jlp_stress_comparison.csv", index=False)

    # ------------------------------------------------------------------
    # Table 2: Annual JLP (Unhedged vs Hedged Spot vs Net Funding-Adjusted) vs HLP
    # ------------------------------------------------------------------
    w["year"] = w.index.strftime("%Y")
    f_yr = df.copy()
    f_yr["year"] = f_yr.index.str[:4]
    dl_hl = hl_dl.dropna(subset=["hl_fees_usd", "hlp_tvl_usd"]).copy()
    dl_hl["year"] = dl_hl["date"].str[:4]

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
            "jlp_hedged_net_funding_cagr_pct": w_cagr(wy["r_jlp_hedged_net"]),
            "jlp_hedged_net_funding_sharpe": w_sr(wy["r_jlp_hedged_net"]),
            "short_perp_carry_ann_pct": round(float(wy["hedge_carry_w"].mean() * ann_w * 100.0), 2),
            "hlp_mean_tvl_M": round(float(hy["hlp_tvl_usd"].mean() / 1e6), 1) if len(hy) else np.nan,
            "hl_mean_daily_fees_k": round(float(hy["hl_fees_usd"].mean() / 1e3), 1) if len(hy) else np.nan,
        })
    t2 = pd.DataFrame(era_rows)
    t2.to_csv(TAB_DIR / "table2_vault_era_comparison.csv", index=False)

    print("=== TABLE 1: JLP LVR DECOMPOSITION, FEE-VOLATILITY & HLP FACTOR REGRESSIONS ===")
    print(t1.to_string(index=False))
    print("\n=== TABLE 2: ANNUAL VAULT SCALING & FUNDING-ADJUSTED HEDGED PERFORMANCE ===")
    print(t2.to_string(index=False))
    print("\n=== TABLE 2B: CLOB HLP VS ORACLE JLP HEDGED IN CALM VS STRESS REGIMES ===")
    print(t2b.to_string(index=False))
    print(f"HLP Cumulative All-Time PnL: ${hlp_all['cum_pnl_usd'].iloc[-1]/1e6:.2f}M | Current Equity: ${hlp_all['account_value_usd'].iloc[-1]/1e6:.2f}M")


def analyze_1h_basis_vecm_and_funding() -> None:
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

    hl_f = hl_f.sort_values(["coin", "ts_ms"]).copy()
    hl_f["ts_ms_hr"] = ((hl_f["ts_ms"] + 60_000) // 3_600_000) * 3_600_000
    hl_f["hl_fund_8h_eq"] = hl_f.groupby("coin")["hl_funding_1h"].rolling(8).sum().reset_index(level=0, drop=True)
    m_fund = bnb_f.merge(
        hl_f[["coin", "ts_ms_hr", "hl_fund_8h_eq"]].rename(columns={"ts_ms_hr": "ts_ms"}),
        on=["coin", "ts_ms"],
        how="inner",
    ).sort_values(["coin", "ts_ms"])
    m_fund["hl_ann_pct"] = m_fund["hl_fund_8h_eq"] * 3.0 * 365.0 * 100.0
    m_fund["bnb_ann_pct"] = m_fund["bnb_funding_8h"] * 3.0 * 365.0 * 100.0
    m_fund["spread_ann_pct"] = m_fund["hl_ann_pct"] - m_fund["bnb_ann_pct"]

    rows = []
    vecm_rows = []
    for coin, g in m_px.groupby("coin"):
        g = g.copy()
        g["dbasis"] = g["spread_log_bps"].diff()
        g["blag"] = g["spread_log_bps"].shift(1)
        g["r_hl_1"] = g["r_hl_1h"].shift(1)
        g["r_bnb_1"] = g["r_bnb_1h"].shift(1)
        g["r_hl_2"] = g["r_hl_1h"].shift(2)
        g["r_bnb_2"] = g["r_bnb_1h"].shift(2)
        g["z_lag"] = (g["lp_hl"] - g["lp_bnb"] - (g["lp_hl"] - g["lp_bnb"]).rolling(24, min_periods=6).mean()).shift(1)
        gc = g.dropna(subset=["dbasis", "blag", "r_hl_1h", "r_bnb_1h", "z_lag", "r_hl_2", "r_bnb_2"]).copy()

        mh = sm.OLS(gc["dbasis"], sm.add_constant(gc["blag"])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        lam = float(mh.params["blag"])
        hl_h = float(-np.log(2.0) / np.log(1.0 + lam)) if -1.0 < lam < 0.0 else np.nan
        gf = m_fund[m_fund["coin"] == coin].copy()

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

        # VECM: Hyperliquid vs Binance 1h
        X_v = sm.add_constant(gc[["z_lag", "r_hl_1", "r_bnb_1", "r_hl_2", "r_bnb_2"]])
        m_hl = sm.OLS(gc["r_hl_1h"], X_v).fit(cov_type="HC3")
        m_bn = sm.OLS(gc["r_bnb_1h"], X_v).fit(cov_type="HC3")
        a_hl, a_bn = float(m_hl.params["z_lag"]), float(m_bn.params["z_lag"])
        E = np.column_stack([m_hl.resid.values, m_bn.resid.values])
        Sigma = np.cov(E, rowvar=False)
        psi = np.array([a_bn, -a_hl])
        tot_v = float(psi @ Sigma @ psi)
        F1 = np.linalg.cholesky(Sigma)
        pF1 = psi @ F1
        is_hl_1 = float((pF1[0] ** 2) / tot_v)
        P = np.array([[0, 1], [1, 0]], dtype=float)
        F2 = np.linalg.cholesky(P @ Sigma @ P.T)
        pF2 = (psi @ P.T) @ F2
        is_hl_2 = float((pF2[1] ** 2) / tot_v)
        f_bnb_hl = m_hl.f_test(["r_bnb_1 = 0", "r_bnb_2 = 0"])
        f_hl_bnb = m_bn.f_test(["r_hl_1 = 0", "r_hl_2 = 0"])

        # Causal OOS Funding Arbitrage: Fast 24h switching (pays 12 bps turnover) vs Static 120d Carry (pays 20 bps RT once per 120d)
        gf["roll24_sp"] = gf["spread_ann_pct"].rolling(3).mean().shift(1)
        gf_o = gf.dropna(subset=["roll24_sp"]).copy()
        pos = np.where(gf_o["roll24_sp"] > 4.0, 1.0, np.where(gf_o["roll24_sp"] < -4.0, -1.0, 0.0))
        turn = np.abs(np.diff(np.r_[0.0, pos]))
        gross_8h = pos * (gf_o["hl_fund_8h_eq"].values - gf_o["bnb_funding_8h"].values)
        net_8h = gross_8h - turn * 0.0012
        ann_net = float(net_8h.mean() * 3.0 * 365.0 * 100.0) if len(gf_o) else 0.0
        # Static Short HL / Long BNB net of 20 bps institutional round-trip fees+slippage over 120d (0.20% * 365/120 = 0.61%/yr)
        raw_static_ann = float((gf["hl_fund_8h_eq"] - gf["bnb_funding_8h"]).mean() * 3.0 * 365.0 * 100.0) if len(gf) else 0.0
        static_net_ann = raw_static_ann - (0.20 * (365.0 / 120.0))

        vecm_rows.append({
            "coin": coin,
            "n_hours": len(gc),
            "alpha_hl": round(a_hl, 3),
            "t_alpha_hl": round(float(m_hl.tvalues["z_lag"]), 2),
            "alpha_bnb": round(a_bn, 3),
            "t_alpha_bnb": round(float(m_bn.tvalues["z_lag"]), 2),
            "hasbrouck_is_hl_mid_pct": round(0.5 * (is_hl_1 + is_hl_2) * 100.0, 2),
            "hasbrouck_is_bnb_mid_pct": round((1.0 - 0.5 * (is_hl_1 + is_hl_2)) * 100.0, 2),
            "granger_p_bnb_to_hl": round(float(f_bnb_hl.pvalue), 4),
            "granger_p_hl_to_bnb": round(float(f_hl_bnb.pvalue), 4),
            "fast_24h_arb_net_apr_pct": round(ann_net, 2),
            "static_120d_arb_net_apr_pct": round(static_net_ann, 2),
        })

    t3 = pd.DataFrame(rows)
    t3b = pd.DataFrame(vecm_rows)
    t3.to_csv(TAB_DIR / "table3_1h_basis_funding.csv", index=False)
    t3b.to_csv(TAB_DIR / "table3b_1h_vecm_hasbrouck_and_fund_arb.csv", index=False)
    m_px.to_csv(PROC_DIR / "hourly_hl_bnb_panel.csv", index=False)
    m_fund.to_csv(PROC_DIR / "funding_8h_hl_bnb.csv", index=False)
    print("\n=== TABLE 3: 120-DAY 1H CROSS-VENUE BASIS REVERSION & FUNDING ===")
    print(t3.to_string(index=False))
    print("\n=== TABLE 3B: 1H VECM HASBROUCK IS, GRANGER CAUSALITY & OOS FUNDING ARB ===")
    print(t3b.to_string(index=False))


def analyze_l2_microstructure() -> None:
    l2 = pd.read_csv(RAW_DIR / "l2_microstructure_4venues.csv")
    agg = l2.groupby(["coin", "venue"], as_index=False).agg(
        spread_bps=("spread_bps", "mean"),
        depth_5bps_k=("depth_5bps_usd", lambda x: x.mean() / 1e3),
        depth_25bps_k=("depth_25bps_usd", lambda x: x.mean() / 1e3),
        slip_10k_bps=("slippage_10k_bps", "mean"),
        slip_50k_bps=("slippage_50k_bps", "mean"),
        slip_100k_bps=("slippage_100k_bps", "mean"),
        slip_250k_bps=("slippage_250k_bps", "mean"),
        slip_500k_bps=("slippage_500k_bps", "mean"),
        hl_oi_M=("hl_oi_usd", lambda x: x.mean() / 1e6 if x.notna().any() else np.nan),
    )
    for c in ["spread_bps", "depth_5bps_k", "depth_25bps_k", "slip_10k_bps", "slip_50k_bps", "slip_100k_bps", "slip_250k_bps", "slip_500k_bps", "hl_oi_M"]:
        agg[c] = agg[c].round(2)
    agg.to_csv(TAB_DIR / "table4_l2_4venue_microstructure.csv", index=False)
    print("\n=== TABLE 4: LIVE 4-VENUE L2 MARKET-IMPACT CURVE ($10K -> $500K MEAN ACROSS 8 PERPS) ===")
    print(agg.groupby("venue")[["spread_bps", "depth_5bps_k", "slip_10k_bps", "slip_50k_bps", "slip_100k_bps", "slip_250k_bps", "slip_500k_bps"]].mean().round(2).to_string())


def main() -> None:
    analyze_jlp_and_hlp()
    analyze_1h_basis_vecm_and_funding()
    analyze_l2_microstructure()


if __name__ == "__main__":
    main()
