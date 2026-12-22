"""
Step 3 (Paper #12): Generate 4 publication-grade 300-DPI figures for
Perp DEX Market Making (Jupiter JLP vs Hyperliquid HLP vs 4-Venue CLOBs).
"""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "data" / "tables"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
})


def main() -> None:
    w = pd.read_csv(PROC_DIR / "jlp_weekly_panel.csv")
    w["dt"] = pd.to_datetime(w["date"])
    d = pd.read_csv(PROC_DIR / "jlp_hlp_daily_panel.csv")
    d["dt"] = pd.to_datetime(d["date"])
    hlp_v = pd.read_csv(RAW_DIR / "hlp_vault_portfolio.csv")
    t3 = pd.read_csv(TAB_DIR / "table3_1h_basis_funding.csv")
    t4 = pd.read_csv(TAB_DIR / "table4_l2_4venue_microstructure.csv")
    hp = pd.read_csv(PROC_DIR / "hourly_hl_bnb_panel.csv")

    # ------------------------------------------------------------------
    # FIGURE 1: Unhedged JLP vs Hedged JLP vs Fee Benchmark & Fee APY Compression
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.0]})
    c_unhedged = 100.0 * (1.0 + w["r_jlp"]).cumprod()
    c_hedged = 100.0 * (1.0 + w["r_jlp_hedged"]).cumprod()
    c_basket = 100.0 * (1.0 + w["r_basket"]).cumprod()
    ax1.plot(w["dt"], c_unhedged, color="#0f766e", linewidth=2.1, label="Jupiter JLP Unhedged NAV ($100 Start)")
    ax1.plot(w["dt"], c_hedged, color="#2563eb", linewidth=2.0, label="Delta-Hedged JLP Alpha (Less Spot Basket Beta = 0.52)")
    ax1.plot(w["dt"], c_basket, color="#dc2626", linewidth=1.3, linestyle="--", alpha=0.8, label="Replicated Spot Index Basket (SOL/ETH/BTC)")
    ax1.set_ylabel("Cumulative Growth ($100 Start)")
    ax1.set_title("A. Jupiter JLP Unhedged vs. Spot-Hedged Weekly Performance (Feb 2024–Dec 2026)", loc="left")
    ax1.legend(loc="upper left", fontsize=8.3, frameon=True, facecolor="white")

    d_f = d.dropna(subset=["jlp_fee_ann_pct"]).copy()
    d_f["fee_ma14"] = d_f["jlp_fee_ann_pct"].clip(upper=120).rolling(14).mean()
    ax2.plot(d_f["dt"], d_f["fee_ma14"], color="#0f766e", linewidth=1.9, label="JLP Gross LP Fee Yield (75% Fees / TVL, 14d MA %)")
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(d["dt"], d["jlp_tvl_usd"] / 1e9, color="#d97706", linewidth=1.4, linestyle=":", label="JLP Pool TVL ($B, Right)")
    ax2.set_ylabel("Annualized Fee Yield (%)")
    ax2_r.set_ylabel("Pool TVL ($ Billions)", color="#b45309")
    ax2.set_title("B. Fee Yield Compression & Liquidity Scaling (41.4% in 2024 → 12.2% in 2026)", loc="left")
    h1_l, l1_l = ax2.get_legend_handles_labels()
    h2_l, l2_l = ax2_r.get_legend_handles_labels()
    ax2.legend(h1_l + h2_l, l1_l + l2_l, loc="upper right", fontsize=8.2, frameon=True, facecolor="white")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_jlp_replication_fee_dilution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 2: Volatility-Fee Surge vs Hyperliquid HLP All-Time Equity/PnL Curve
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"width_ratios": [1.0, 1.15]})

    sc_df = d.dropna(subset=["jlp_fee_ann_pct", "r_sol"]).copy()
    sc_df["sol_abs"] = sc_df["r_sol"].abs() * 100.0
    sc_df = sc_df[sc_df["sol_abs"] <= 20.0]
    ax1.scatter(sc_df["sol_abs"], sc_df["jlp_fee_ann_pct"].clip(upper=140), alpha=0.35, s=18, color="#0f766e", edgecolors="none")
    xs = np.linspace(0, 16, 100)
    slope = 3.2914
    inter = sc_df["jlp_fee_ann_pct"].mean() - slope * sc_df["sol_abs"].mean()
    ax1.plot(xs, inter + slope * xs, color="#dc2626", linewidth=2.0, label="HAC Fit: +3.29 pp / 1% |ΔSOL| (t = +9.06)")
    ax1.set_xlabel("Absolute Daily SOL Spot Move (|r_SOL|, %)")
    ax1.set_ylabel("Daily Annualized JLP LP Fee APY (%)")
    ax1.set_title("A. JLP Fee Yield Surges on Volatile Jump Days", loc="left")
    ax1.legend(loc="upper left", fontsize=8.3, frameon=True, facecolor="white")

    hlp_all = hlp_v[hlp_v["window"] == "allTime"].sort_values("ts_ms").copy()
    hlp_all["dt"] = pd.to_datetime(hlp_all["ts_ms"], unit="ms", utc=True)
    ax2.plot(hlp_all["dt"], hlp_all["cum_pnl_usd"] / 1e6, color="#2563eb", linewidth=2.2, label="HLP Cumulative Trading PnL ($M)")
    ax2.fill_between(hlp_all["dt"], 0, hlp_all["account_value_usd"] / 1e6, color="#93c5fd", alpha=0.35, label="HLP Vault Equity / TVL ($M)")
    ax2.set_ylabel("USD ($ Millions)")
    ax2.set_title("B. Hyperliquid HLP Vault: Delta-Neutral PnL (+$141.9M Cumulative)", loc="left")
    ax2.legend(loc="upper left", fontsize=8.3, frameon=True, facecolor="white")
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_jlp_volatility_and_hlp_vault.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 3: 120-Day 1h Basis Reversion & Cross-Venue Funding Premia (HL vs Binance)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"width_ratios": [1.15, 1.0]})

    for coin, clr in [("BTC", "#2563eb"), ("ETH", "#7c3aed"), ("SOL", "#0f766e")]:
        g = hp[hp["coin"] == coin].sort_values("ts_ms").copy()
        g["dt"] = pd.to_datetime(g["ts_ms"], unit="ms", utc=True)
        ax1.plot(g["dt"], g["spread_log_bps"].rolling(24).mean(), linewidth=1.3, color=clr, label=f"{coin} (HL–BNB 24h MA)")
    ax1.axhline(0.0, color="black", linewidth=0.8, alpha=0.5)
    ax1.set_ylabel("HL minus Binance Basis (bps)")
    ax1.set_title("A. 120-Day Cross-Venue Perpetual Basis (Mean +1.3 to +1.6 bps)", loc="left")
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="white")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))

    x = np.arange(len(t3))
    w_bar = 0.36
    ax2.bar(x - w_bar / 2, t3["half_life_hrs"], width=w_bar, color="#0f766e", edgecolor="black", linewidth=0.4, label="Basis Half-Life (Hours)")
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.bar(x + w_bar / 2, t3["fund_spread_ann_pct"], width=w_bar, color="#f59e0b", edgecolor="black", linewidth=0.4, label="HL–BNB Funding Spread (% p.a., Right)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(t3["coin"])
    ax2.set_ylabel("Basis Mean-Reversion Half-Life (Hours)")
    ax2_r.set_ylabel("Funding Premium (% p.a.)", color="#b45309")
    ax2.set_ylim(0, 3.05)
    ax2_r.set_ylim(0, 5.8)
    ax2.set_title("B. Arbitrage Half-Life (1.1–2.5h) vs. Funding Spread", loc="left")
    h1_b, l1_b = ax2.get_legend_handles_labels()
    h2_b, l2_b = ax2_r.get_legend_handles_labels()
    ax2.legend(h1_b + h2_b, l1_b + l2_b, loc="upper left", fontsize=7.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_1h_basis_and_funding_dispersion.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 4: Live 4-Venue L2 Microstructure: Touch Spreads vs $100k Impact
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))

    coins_order = ["BTC", "ETH", "SOL", "HYPE", "XRP", "DOGE", "SUI", "AVAX"]
    venues = [("Hyperliquid", "#0f766e"), ("Binance", "#d97706"), ("Bybit", "#2563eb"), ("OKX", "#64748b")]
    x = np.arange(len(coins_order))
    bw = 0.19

    for i, (vn, clr) in enumerate(venues):
        sub = t4[t4["venue"] == vn].set_index("coin").reindex(coins_order)
        ax1.bar(x + (i - 1.5) * bw, sub["spread_bps"].fillna(0), width=bw, color=clr, edgecolor="black", linewidth=0.35, label=vn)
        ax2.bar(x + (i - 1.5) * bw, sub["slip_100k_bps"].fillna(0), width=bw, color=clr, edgecolor="black", linewidth=0.35, label=vn)

    ax1.set_xticks(x)
    ax1.set_xticklabels(coins_order, fontsize=8.5)
    ax1.set_ylabel("Bid-Ask Spread (bps)")
    ax1.set_title("A. Inside Touch Spread (HL 0.33 vs. 1.13–1.16 bps CEX)", loc="left")
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white")

    ax2.set_xticks(x)
    ax2.set_xticklabels(coins_order, fontsize=8.5)
    ax2.set_ylabel("$100k Sweep VWAP Slippage (bps)")
    ax2.set_title("B. $100k Execution Slippage (BNB 2.78 vs. HL 3.38 bps)", loc="left")
    ax2.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_l2_microstructure_4venues.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated 4 Paper #12 figures cleanly.")


if __name__ == "__main__":
    main()
