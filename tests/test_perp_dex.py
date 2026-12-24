"""Invariant and reproducibility tests for Paper #12 (deepened edition)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_panel_sizes_and_integrity():
    w = pd.read_csv(ROOT / "data" / "processed" / "jlp_weekly_panel.csv")
    hp = pd.read_csv(ROOT / "data" / "processed" / "hourly_hl_bnb_panel.csv")
    fn = pd.read_csv(ROOT / "data" / "processed" / "funding_8h_hl_bnb.csv")
    l2 = pd.read_csv(ROOT / "data" / "raw" / "l2_microstructure_4venues.csv")

    assert len(w) >= 150
    assert len(hp) >= 17000
    assert len(fn) >= 2000  # 360 x 6 = 2,160 aligned 8h periods
    assert l2["venue"].nunique() == 4
    assert l2["coin"].nunique() == 8


def test_econometric_invariants():
    t1 = pd.read_csv(ROOT / "data" / "tables" / "table1_jlp_lvr_regressions.csv")
    t2 = pd.read_csv(ROOT / "data" / "tables" / "table2_vault_era_comparison.csv")
    t2b = pd.read_csv(ROOT / "data" / "tables" / "table2b_hlp_vs_jlp_stress_comparison.csv")
    t3 = pd.read_csv(ROOT / "data" / "tables" / "table3_1h_basis_funding.csv")
    t3b = pd.read_csv(ROOT / "data" / "tables" / "table3b_1h_vecm_hasbrouck_and_fund_arb.csv")
    t4 = pd.read_csv(ROOT / "data" / "tables" / "table4_l2_4venue_microstructure.csv")

    assert t1[t1["model"].str.contains("Model 1")]["r2"].iloc[0] > 0.70
    fee_slope = t1[(t1["model"].str.contains("Model 3")) & (t1["variable"] == "sol_abs_pct")].iloc[0]
    assert fee_slope["coef"] > 2.5 and fee_slope["p_hac"] < 0.001

    assert len(t2) == 3
    assert "jlp_hedged_net_funding_cagr_pct" in t2.columns
    assert t2b.iloc[1]["hlp_win_rate_pct"] >= 90.0  # crisis win rate

    assert len(t3) == 6
    assert len(t3b) == 6
    assert (t3["ret_corr_1h"] > 0.995).all()
    assert (t3["ar1_t_hac"] < -5.0).all()
    assert (t3b["static_120d_arb_net_apr_pct"] > 0.0).all()

    assert len(t4) == 32
    assert (t4["spread_bps"] > 0).all()
    assert (t4["slip_100k_bps"].dropna() > 0).all()
    assert (t4["slip_500k_bps"].dropna() > 0).all()


def test_oct10_systemic_cascade_event_study():
    t5 = pd.read_csv(ROOT / "data" / "tables" / "table5_oct10_systemic_cascade.csv")
    hlp = t5[t5["venue_vault"].str.contains("Hyperliquid HLP")].iloc[0]
    jlp = t5[t5["venue_vault"].str.contains("Jupiter JLP")].iloc[0]
    assert hlp["crash_day_ret_pct"] > 8.0 and hlp["tvl_change_pct"] > 35.0
    assert jlp["crash_day_ret_pct"] < -5.0 and jlp["tvl_change_pct"] < -10.0


def test_deliverables():
    for f in [
        "fig1_jlp_replication_fee_dilution.png",
        "fig2_jlp_volatility_and_hlp_vault.png",
        "fig3_1h_basis_and_funding_dispersion.png",
        "fig4_l2_microstructure_4venues.png",
        "fig5_hlp_crisis_alpha_and_l2_impact.png",
        "fig6_oct10_cascade_hlp_vs_jlp.png",
    ]:
        p = ROOT / "figures" / f
        assert p.exists() and p.stat().st_size > 40_000
    assert (ROOT / "paper" / "PAPER.md").exists()
    assert (ROOT / "paper" / "PAPER.pdf").exists()
