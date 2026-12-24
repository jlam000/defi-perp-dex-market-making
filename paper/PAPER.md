# Decentralized Perpetual Market-Making: Oracle Pools (`Jupiter JLP`), CLOB Vaults (`Hyperliquid HLP`), and Cross-Venue Orderbook Execution

**Dr. Tsz Leung Lam**
*Independent Researcher, Hong Kong*
*Repository:* [https://github.com/jlam000/defi-perp-dex-market-making](https://github.com/jlam000/defi-perp-dex-market-making)
**JEL Classification:** G12, G13, G14, G23
**Keywords:** Perpetual DEX, Market Making, Jupiter JLP, Hyperliquid HLP, Loss-Versus-Rebalancing (LVR), Hasbrouck Information Share, Funding Carry, Orderbook Microstructure
Date: December 22, 2026

---

## Abstract

We conduct an institutional audit comparing oracle-priced perpetual liquidity pools (`Jupiter JLP`, Solana; `2024–2026`) against on-chain central limit order book (CLOB) market-making (`Hyperliquid HLP`; `2023–2026`) and centralized derivatives leaders (`Binance`, `Bybit`, `OKX`) across 151 weekly JLP observations (`$531M–$2.6B` TVL), 3,171 daily Binance funding rows, 79 bi-weekly `HLP` portfolio windows (`+$141.89M` net PnL), 17,244 hourly matched bars (`2,874` hours × `6` perpetuals), 2,160 aligned 8-hour funding observations, and 80 multi-size (`$10k–$500k`) four-venue L2 orderbook snapshots. First, `Jupiter JLP` acts empirically as a `0.52`-beta crypto fund ($\beta_{\text{SOL}} = 0.1957$, $\beta_{\text{ETH}} = 0.1508$, $\beta_{\text{BTC}} = 0.1753$; weekly $R^2 = 0.7681$) whose headline fee yield surges with realized spot moves (`+3.29 pp` per `1%` `|ΔSOL|`, $t = +9.06$). Removing directional spot exposure and incorporating real `SOL/ETH/BTC` short-perp hedge carry (`+6.69%` p.a. in `2024` vs. `+0.92%` in `2026`) plus `5 bps/wk` rebalancing friction reveals a striking erosion: net realizable hedged `JLP` fell from `+39.21%` (`1.52` Sharpe in `2024`) and `+14.07%` (`0.99` Sharpe in `2025`) to **`+0.04%` (`0.06` Sharpe) in `2026`**, losing essentially `100%` of its `13.25%` gross fees to rebalancing drag, shrinking funding carry, and trader-PnL leakage (`-0.088 pp` per `1%` weekly `|SOL|`, $t = -1.62$). Second, by contrast, a bi-weekly factor regression confirms `Hyperliquid HLP` carries **zero directional crypto betas** (`r_BTC` $t = -0.10$, `r_ETH` $t = -1.17$, `r_SOL` $t = +0.87$) alongside positive alpha (`+0.419%` bi-weekly, $t = +2.00$) and **counter-cyclical crisis convexity**: across the top 15% spot-volatility windows (`17.2%` mean `|ΔBTC|`), `HLP` surged to **`+36.52%` annualized returns with a `100.0%` win rate (12/12 windows)** versus only `41.7%` positive periods for hedged `JLP`. Third, at 1-hour resolution (`2,874` bars/pair), `Hyperliquid` and `Binance` co-move at $r = 0.9983\text{–}0.9996$ with symmetric `49.7%–50.1%` Hasbrouck Information Shares and `1.08–2.52h` basis half-lives ($t = -9.0$ to $-20.3$), while persistent `+1.21%` to `+3.42%` p.a. `HL - BNB` funding premia defeat naive 24-hour switching strategies (`-16.6%` to `-29.1%` net APR after `12 bps` turnover) yet yield `+0.60%` to `+2.81%` p.a. net for low-turnover 120-day static carry. Finally, four-venue L2 sweeps from `$10k` to `$500k` reveal an execution crossover: `Binance` holds lower slippage at `$10k–$100k` (`2.82 vs. 3.33 bps`), whereas `Hyperliquid`'s deep `±5 bps` maker grid (`$1,980.6k` vs. `$1,145.5k` Binance) achieves tighter inside touch spreads (`0.33 vs. 1.09 bps`) and **undercuts all three centralized exchanges at `$500k` institutional ticket size (`8.31 vs. 8.73–11.90 bps`)**.

---

## 1. Introduction

Decentralized perpetual futures have split into two rival architectures: **oracle-priced passive liquidity pools** (`Jupiter JLP`, Solana) that execute trader orders at zero price impact against off-chain Pyth/Chainlink feeds and leave LPs holding residual basket beta and adverse selection; and **on-chain central limit order books (CLOBs)** (`Hyperliquid` and its delta-neutral backstop/market-making vault `HLP`, `$135.53M` equity) that operate with centralized-grade matching engines and active inventory quoting.

Understanding which architecture delivers sustainable institutional risk-adjusted market-making returns requires moving past headline unhedged APYs and touch-quote snapshots. Following Milionis et al. (2022) on Loss-Versus-Rebalancing (LVR) and Hasbrouck (1995) on multi-venue price discovery, we test four hypotheses through **December 2026**:

1. **H1 (Factor Beta & LVR / Carry Erosion):** *Headline `JLP` returns are dominated by unhedged `0.52`-beta crypto exposure; stripping spot beta with realistic short-perp hedge carry and rebalancing friction leaves near-zero net returns in low-carry chop (`2026`) as LVR and trader alpha absorb pool fees.*
2. **H2 (CLOB Counter-Cyclical Crisis Alpha):** *Active CLOB market-making (`Hyperliquid HLP`) exhibits zero directional spot beta while earning positive volatility/liquidation alpha specifically during extreme spot crash regimes (`|ΔBTC|` top tail).*
3. **H3 (Symmetric 1h Discovery & Turnover-Bound Funding Arbitrage):** *On-chain CLOB `Hyperliquid` shares marginal price discovery ~50/50 with `Binance`, while transaction-cost turnover renders fast 24h funding arbitrage unprofitable, bounding persistent `+1.2%–3.4%` p.a. funding differentials.*
4. **H4 (L2 Market-Impact Crossover Frontier):** *Depth concentration within `±5 bps` allows top on-chain CLOBs to beat CEXs both at the touch (`$0`) and on large institutional sweeps (`$500k`), while centralized leaders hold a narrow edge on mid-tier retail/bot tickets (`$10k–$100k`).*

---

## 2. Data Architecture

We construct an open, end-to-end reproducible dataset from `DeFiLlama`, `Hyperliquid Info API`, `Binance`, `Bybit`, and `OKX` (`scripts/01_fetch_all_data.py`):
1. **Weekly `JLP` + Real Hedge Funding Panel (`151` non-overlapping `W-SUN` weeks, Feb 2024–Dec 2026):** Aligning DeFiLlama `JLP` NAV, TVL, and `1,057` daily protocol fee entries cleanly with `3,171` daily Binance spot and perpetual funding rows (`SOLUSDT`, `ETHUSDT`, `BTCUSDT`).
2. **`Hyperliquid HLP` Bi-Weekly Portfolio Panel (`79` overlapping 2-week windows `2024–2026`, `105` total snapshots since May 2023):** Direct `vaultDetails` cumulative trading PnL (`+$141.89M`) and account-value equity aligned cleanly to Binance spot returns and realized variance.
3. **120-Day Cross-Venue 1-Hour Microstructure (`2,874` matched hours × `6` perpetuals = `17,244` hourly bars + `2,160` aligned 8h funding periods):** Matched `Hyperliquid` vs. `Binance Futures` candles and funding across `BTC`, `ETH`, `SOL`, `XRP`, `DOGE`, and `SUI`.
4. **Multi-Size Four-Venue L2 Depth (`80` simultaneous snapshots across `8` pairs):** Synchronized L2 books across `Hyperliquid` (merging tick-level quotes with `nSigFigs=4`), `Binance`, `Bybit`, and contract-scaled `OKX` across `BTC`, `ETH`, `SOL`, `HYPE`, `XRP`, `DOGE`, `SUI`, and `AVAX`, with 100% fill completion across all `$10k`, `$50k`, `$100k`, `$250k`, and `$500k` sweep buckets (`24/24` per venue; `8/8` OKX).

---

## 3. Empirical Results

### 3.1 `JLP` Replication, LVR Leakage & `HLP` Zero-Beta Crisis Factor Audit (H1–H2)

Table 1 reports Newey–West HAC regressions for weekly `JLP` index replication (`Model 1`), hedged LVR/jump leakage attribution (`Model 2B`), daily fee elasticity (`Model 3`), and bi-weekly `Hyperliquid HLP` factor exposures (`Model 4`).

| Model Specification | Variable | Coef | HAC SE | t-stat | p-val | N | R2 |
|---|---|---:|---:|---:|---:|---:|---:|
| **Model 1: Weekly `JLP` Index Replication** | `r_sol` / `r_eth` / `r_btc` | **+0.196 / +0.151 / +0.175** | 0.069 / 0.038 / 0.075 | **+2.82 / +3.99 / +2.33** | <= 0.020 | 151 | **0.7681** |
| **Model 2B: `JLP` Net Leakage (%)** | `lvr_var_proxy_w_pct` | +2.6353 | 2.0739 | +1.27 | 0.2038 | 151 | 0.0578 |
| Model 2B: `JLP` Net Leakage (%) | `abs_sol_jump_pct` | -0.0877 | 0.0540 | -1.62 | 0.1044 | 151 | 0.0578 |
| **Model 3: Daily `JLP` Fee APY (%)** | `sol_abs_pct` | **+3.2914** | 0.3634 | **+9.06** | **0.0000** | 1,057 | 0.1411 |
| **Model 4: Bi-Weekly `HLP` Return (%)** | `const` (2-wk alpha %) | **+0.4187** | 0.2095 | **+2.00** | **0.0456** | 79 | 0.0729 |
| Model 4: Bi-Weekly `HLP` Return (%) | `r_btc_pct` | -0.0024 | 0.0238 | -0.10 | 0.9206 | 79 | 0.0729 |
| Model 4: Bi-Weekly `HLP` Return (%) | `r_eth_pct` | -0.0197 | 0.0168 | -1.17 | 0.2423 | 79 | 0.0729 |
| Model 4: Bi-Weekly `HLP` Return (%) | `r_sol_pct` | +0.0168 | 0.0192 | +0.87 | 0.3828 | 79 | 0.0729 |
| Model 4: Bi-Weekly `HLP` Return (%) | `rvar_btc_pct` | +0.3732 | 0.2762 | +1.35 | 0.1766 | 79 | 0.0729 |

*Factor replication (`JLP`), weekly leakage sensitivity, daily volatility-fee elasticity, and bi-weekly `Hyperliquid HLP` factor regressions (Newey-West HAC SEs).*

Two fundamental distinctions emerge between Oracle Pools and CLOB Vaults:
1. **Oracle Pool Beta + Funding-Adjusted Erosion (Table 2):** `JLP` carries a stable `0.5218` combined crypto beta ($R^2 = 0.7681$). Table 2 tracks annual evolution incorporating **actual short-perp funding carry** (`bs*fn_sol + be*fn_eth + bb*fn_btc`) minus `5 bps` weekly rebalancing turnover. In the 2024 bull regime, short perp hedges *earned* **+6.69% p.a. carry**, propelling realizable net hedged `JLP` to **+39.21% CAGR (`1.52` Sharpe)**. By `2026`, pool fee yields compressed (`45.68% -> 13.25%`), short perp carry dried up (**+0.92% p.a.**), and rebalancing costs plus trader-PnL leakage (`-0.088 pp` per `1%` weekly `|ΔSOL|`, $t = -1.62$) drove realizable hedged `JLP` down to **`+0.04%` CAGR (`0.06` Sharpe)** while unhedged LPs suffered `-28.44%` (`-34.23%` MaxDD).
2. **CLOB Vault Neutrality & Counter-Cyclical Crisis Alpha (Table 2B & Figure 5A):** Unlike `JLP`, `Hyperliquid HLP` exhibits **zero statistical loading on BTC ($t = -0.10$), ETH ($t = -1.17$), or SOL ($t = +0.87$)** alongside statistically significant `+0.4187%` bi-weekly alpha ($t = +2.00$). Even more decisively, Table 2B splits the `79` bi-weekly periods (`2024–2026`) by underlying spot turbulence: during **Top-15% BTC Stress/Crash Windows** (`17.24%` mean `|ΔBTC|`, $N = 12$), active CLOB market-making and liquidation backstops lifted `HLP` to **+36.52% annualized returns with a `100.0%` positive win rate (12/12 crises)**, whereas hedged `JLP` dropped to a `41.7%` win rate!

| Year | Weeks | `JLP` TVL (\$M) | Gross Fee (%) | Unhedged CAGR (%) | Hedged CAGR (Spot) | Short Perp Carry (%) | Net Realizable Hedge CAGR (%) | Net Hedge Sharpe | `HLP` TVL (\$M) | `HL` Daily Fees (\$k) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **2024** | 47 | 634.8 | **45.68** | +119.96 | +33.55 | **+6.69** | **+39.21** | **1.52** | 408.6 | 1,553.0 |
| **2025** | 52 | **1,696.1** | 17.99 | +8.19 | +15.10 | +1.71 | +14.07 | 0.99 | 402.7 | **2,598.4** |
| **2026** | 52 | 766.9 | **13.25** | **-28.44** | +1.74 | **+0.92** | **+0.04** | **0.06** | 275.1 | **2,561.7** |

*Annual comparison of `Jupiter JLP` (unhedged, spot-hedged before friction, and funding + 5 bps/wk cost-adjusted realizable hedge) vs. Hyperliquid TVL/fee scaling.*

| Stress Regime Split (`2024–2026`) | Bi-Wk Obs | Mean Abs. `BTC` (%) | `HLP` Ann. Return (%) | `HLP` Win Rate (%) | `JLP` Hedged Ann. (%) | `JLP` Hedged Win Rate (%) |
|---|---:|---:|---:|---:|---:|---:|
| Calm Regimes (`<85th` pctile Abs. `BTC`) | 67 | 4.82 | +16.08 | **92.5%** | +16.25 | 55.2% |
| **Stress / Crash (`Top 15%` Abs. `BTC`)** | 12 | **17.24** | **+36.52** | **100.0%** | +17.56 | **41.7%** |
| Full Sample (`2024–2026`) | 79 | 6.71 | +19.18 | 93.7% | +16.45 | 53.2% |

*Counter-cyclical crisis performance of active CLOB vault (`Hyperliquid HLP`) vs. passive oracle AMM (`Jupiter JLP` spot-hedged).*

![Jupiter JLP Unhedged vs. Funding-Adjusted Realizable Hedge and Dilution](../figures/fig1_jlp_replication_fee_dilution.png)

![JLP Fee Volatility Surge vs. Hyperliquid HLP Equity Curve](../figures/fig2_jlp_volatility_and_hlp_vault.png)

---

### 3.2 120-Day 1h VECM Price Discovery & Cross-Venue Funding Arbitrage (H3)

Table 3 combines 2,874 matched 1-hour candles, 360 aligned 8-hour funding resets per coin (`2,160` observations), 1h VECM Hasbrouck Information Shares, and causal OOS cross-venue funding arbitrage across all six assets.

| Perp | 1h Corr | Basis (bps) | Half-Life (hrs) | `HL - BNB` Fund (% p.a.) | Fund Corr | Hasbrouck IS Mid (`HL / BNB %`) | Fast 24h Switch APR (%) | Static 120d Net APR (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BTC` | **0.9996** | +1.33 | 2.34 ($t=-9.0$) | **+2.91%** | 0.232 | 49.71 / 50.29 | -22.46% | **+2.30%** |
| `ETH` | **0.9996** | +1.58 | 2.52 ($t=-11.9$) | **+3.42%** | 0.511 | 50.02 / 49.98 | -29.11% | **+2.81%** |
| `SOL` | 0.9993 | +1.26 | **1.10** ($t=-13.6$) | +2.26% | 0.479 | 49.93 / 50.07 | -28.57% | **+1.65%** |
| `SUI` | 0.9983 | +2.53 | **1.08** ($t=-20.3$) | +2.60% | **0.654** | 50.14 / 49.86 | -23.60% | **+2.00%** |
| `XRP` | 0.9990 | +1.68 | 1.27 ($t=-17.3$) | +2.22% | 0.498 | 50.11 / 49.89 | -19.77% | **+1.61%** |
| `DOGE` | 0.9985 | +2.29 | 1.15 ($t=-16.9$) | +1.21% | 0.425 | 49.99 / 50.01 | -16.61% | **+0.60%** |

*120-day 1h integration (`2,874` hours), aligned 8h funding correlations (`360` resets/coin), Hasbrouck Information Shares, and fast-turnover vs. static carry arbitrage net returns.*

On-chain CLOB `Hyperliquid` and `Binance` co-move almost seamlessly (`r = 0.9983–0.9996`), split 1-hour price discovery ~`50% / 50%` across every major pair (`Hasbrouck IS = 49.7%–50.1%`), and mean-revert within `1.08–2.52` hours ($t = -9.0$ to $-20.3$). Crucially, out-of-sample backtesting explains why persistent `+1.21%` to `+3.42%` p.a. funding spreads remain unarbitraged: chasing 24-hour funding fluctuations while paying `12 bps` round-trip cross-exchange execution loses `-16.61%` to `-29.11%` annualized net APR, whereas holding a **static 120-day `Short HL / Long Binance` leg** (`20 bps` amortized entry+exit cost) earns `+0.60%` to **`+2.81%` net APR** (`ETH`), strictly bounding residual funding premia inside execution and capital costs.

![120-Day 1h Perpetual Basis Reversion and Funding Dispersion](../figures/fig3_1h_basis_and_funding_dispersion.png)

---

### 3.3 Live Four-Venue L2 Depth & the `$500k` Institutional Slippage Crossover (H4)

Table 4 reports live four-venue L2 depth and round-half market-sweep slippage curves from **`$10k` through `$500k`** across all eight pairs (`100%` sweep fill completion across every snapshot).

| Venue | Touch Spread (bps) | `±5 bps` Depth (\$k) | `$10k` Slip (bps) | `$50k` Slip (bps) | `$100k` Slip (bps) | `$250k` Slip (bps) | `$500k` Slip (bps) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`Hyperliquid` (On-Chain)** | **0.33** | **1,980.6** | 0.90 | 2.21 | 3.33 | 5.44 | **8.31** |
| **`Binance` (CEX Leader)** | 1.09 | 1,145.5 | **0.82** | **1.83** | **2.82** | **5.40** | 8.73 |
| **`Bybit` (CEX)** | 1.09 | 951.1 | 1.26 | 2.66 | 3.92 | 6.88 | 10.98 |
| **`OKX` (CEX)** | 1.09 | 1,245.6 | 1.05 | 2.65 | 4.02 | 7.49 | 11.90 |

*Four-venue live L2 spreads, ±5 bps depth, and size-slippage impact frontier (`$10k` to `$500k` uniform across all 8 perpetual pairs).*

Measuring the complete size-impact curve exposes a sharp microstructural crossover (`Figure 4` & `Figure 5B`): while `Binance` offers tightest execution for mid-sized `$10k–$100k` sweeps (`2.82 vs. 3.33 bps`), `Hyperliquid` holds **`1.73x` deeper liquidity within `±5 bps` (`$1,980.6k` vs. `$1,145.5k`)** alongside `0.33 bps` sub-tick touch spreads—enabling the on-chain CLOB to catch `Binance` at `$250k` (`5.44 vs. 5.40 bps`) and **undercut all three centralized exchanges at `$500k` institutional ticket sizes (`8.31 bps` vs. `8.73–11.90 bps`)**.

![Live Four-Venue L2 Spreads and $100k Execution Slippage](../figures/fig4_l2_microstructure_4venues.png)

![CLOB HLP Crisis Alpha vs Oracle Pool and 4-Venue Size-Slippage Frontier](../figures/fig5_hlp_crisis_alpha_and_l2_impact.png)

---

### 3.4 The October 10, 2025 Systemic Liquidation Cascade: Flight-to-Quality into `HLP` vs. `JLP` Drawdown

To isolate the structural divergence between active CLOB liquidation capture and passive oracle-pool inventory during an extreme systemic tail event, Table 5 and Figure 6 examine the **October 10, 2025 liquidation cascade** (`BTC -7.31%`, `ETH -12.33%`, `SOL -14.71%` close-to-close, synchronous with the Binance `USDEUSDT` `-3,500 bps` and `BNSOL/SOL` `-8,804 bps` cross-margin flash crashes documented in companion Papers #16 and #17).

| Venue / Vault (`Oct 9 – Oct 16, 2025` Event Window) | Realized Return (%) | Oct 10 Fees (`$M`) | Fee Multiple vs. Sep Avg | TVL Pre Oct 9 (`$M`) | TVL Oct 16 (`$M`) | 7d TVL Flow (`$M` / `%`) | Event Mechanics |
|---|---:|---:|---:|---:|---:|---:|---|
| **`Hyperliquid HLP` (Active CLOB Vault)** | **+9.70%** (`14d`) | **10.00** | 2.84× | 385.8 | **560.6** | **+$174.8M (+45.3%)** | **`+$41.44M` PnL (`29.2%` of all-time HLP PnL)** |
| **`Jupiter JLP` (Passive Oracle Pool)** | **-8.27%** (`1d`) | **9.94** | **7.37×** | 2,048.4 | 1,774.0 | **-$274.4M (-13.4%)** | `132.8%` single-day fee APR overwhelmed by inventory beta |
| `Drift Protocol` (Solana Perp DEX) | -14.71% (`SOL`) | — | — | 1,504.4 | 1,326.7 | -$177.7M (-11.8%) | Cross-margin collateral contraction |

The event study exposes the ultimate institutional asymmetry of on-chain market-making: even though `Jupiter JLP` generated a `7.37×` single-day fee explosion (`$9.94M`, `132.8%` annualized fee APR), unhedged inventory beta inflicted an `-8.27%` crash-day NAV drop and `-$274.4M` (`-13.4%`) TVL contraction. Over the exact same crash window, **`Hyperliquid HLP` captured `+$41.44M` in liquidation-backstop profits (`+9.70%` 14-day return, representing `29.2%` of all-time HLP PnL)**, sparking a massive **`+$174.8M` (`+45.3%`) flight-to-quality capital surge** into the CLOB vault within six days.

![October 10 Systemic Liquidation Cascade: Flight-to-Quality into HLP vs JLP](../figures/fig6_oct10_cascade_hlp_vs_jlp.png)

---

## 4. Conclusion

DeFi perpetual market-making has bifurcated sharply on risk-adjusted economics. Passive oracle pools (`Jupiter JLP`) wrap `0.52` crypto beta behind cyclical trading fees (`45.7% -> 13.3%`) whose delta-hedged net return, once adjusted for real short-perp carry and rebalancing costs, fell from `+39.21%` (`2024`) to **`+0.04%` (`0.06` Sharpe) in `2026`**. By contrast, active on-chain CLOB market-making (`Hyperliquid HLP`, `+$141.89M` net PnL) carries zero spot betas ($p > 0.24$), surged to **`+36.52%` annualized with `100%` positive periods during Top-15% stress crashes**, shares 1-hour price discovery ~50/50 with `Binance`, and now surpasses all major CEX orderbooks both at inside touch (`0.33 bps`) and `$500k` sweep execution (`8.31 bps`).

---

## References

- Milionis, J., Moallemi, C. C., Roughgarden, T., & Zhang, A. L. (2022). Automated market making and loss-versus-rebalancing. *arXiv:2208.06046*.
- Hasbrouck, J. (1995). One security, many markets: Determining the contributions to price discovery. *Journal of Finance*, 50(4), 1175–1199.
- Lam, T. L. (2026a). Funding-rate dispersion and basis dynamics across centralised and on-chain perpetual futures: Evidence from Solana. *Working Paper*.
- Lam, T. L. (2026b). Who captures the on-chain rent? Fat protocols vs. thin apps across \$3.4 trillion in Solana execution-stack flows. *Working Paper*.
- Lam, T. L. (2026c). The synthetic dollar peg: Perpetual funding carry, collateral-loop unwinds, and flash de-peg contagion in `Ethena USDe/sUSDe`. *Working Paper* (`synthetic-dollar-basis`).
- Lam, T. L. (2026d). Multi-LST market microstructure on Solana: Captive distribution premia, cross-DEX Law of One Price, and flash de-peg arbitrage. *Working Paper* (`solana-multi-lst-microstructure`).
