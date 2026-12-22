# Decentralized Perpetual Market-Making: Oracle Pools (`Jupiter JLP`), CLOB Vaults (`Hyperliquid HLP`), and Cross-Venue Orderbook Execution

**Dr. Tsz Leung Lam**  
*Independent Researcher, Hong Kong*  
*Repository:* [https://github.com/jlam000/defi-perp-dex-market-making](https://github.com/jlam000/defi-perp-dex-market-making)  
*JEL Classification:* G12, G13, G14, G23  
*Date:* December 22, 2026

---

## Abstract

We evaluate the economic incidence, hedging efficiency, cross-venue price discovery, and live limit-order-book microstructure of decentralized perpetual futures exchanges relative to centralized derivatives leaders. Combining a 151-week panel of Solana's oracle-priced perpetual liquidity pool (`Jupiter JLP`, February 2024–December 2026; \$531M–\$2.6B TVL), 1,057 daily protocol fee observations, Hyperliquid's delta-neutral market-making vault (`HLP`, May 2023–December 2026; +\$141.89M cumulative PnL), 17,274 matched 1-hour perpetual bars (`Hyperliquid` vs. `Binance` across six pairs over 120 days), and 80 live four-venue L2 orderbook snapshots (`Hyperliquid`, `Binance`, `Bybit`, `OKX`), we establish four empirical results. First, `Jupiter JLP` behaves empirically as a 0.52-beta multi-asset crypto fund ($\beta_{\text{SOL}} = 0.1957$, $p = 0.0048$; $\beta_{\text{ETH}} = 0.1508$, $p = 0.0001$; $\beta_{\text{BTC}} = 0.1753$, $p = 0.0197$; weekly $R^2 = 0.7681$) whose headline gross fee APY surges on volatile market days ($+3.29\text{ pp}$ per $1\%$ absolute `SOL` move, HAC $t = +9.06$, $p < 0.0001$), yet exposes unhedged LPs to `-27.75%` to `-34.23%` directional drawdowns. Second, removing spot beta exposes structural fee dilution and counter-party leakage: as `JLP` TVL expanded from \$634.8M (`2024`) to \$1,696.1M (`2025`), gross fee APY fell from `45.68%` to `17.99%` (`13.25%` in `2026`), while net weekly hedged CAGR dropped from `+33.55%` (`2024`) and `+15.10%` (`2025`) to just `+1.74%` (`0.20` Sharpe) in `2026`—retaining only `13%` of accrued protocol fees against winning trader flow and index rebalancing drag. By contrast, Hyperliquid's delta-neutral `HLP` CLOB vault generated `+\$141.89M` cumulative PnL (`8.31%` trailing APR) without directional spot beta. Third, over 2,879 hourly observations across six assets, on-chain CLOB `Hyperliquid` tracks `Binance` futures at $r = 0.9983\text{–}0.9996$, carrying a small positive basis (`+1.26` to `+2.53 bps`) that mean-reverts significantly ($t = -9.1$ to $-20.4$) with `1.07–2.51` hour half-lives. Fourth, across 80 simultaneous four-venue L2 orderbooks, `Hyperliquid` posts the tightest mean touch bid-ask spread (`0.33 bps` vs. `1.13–1.16 bps` CEXs) and deeper $\pm 5\text{ bps}$ liquidity (\$1.98M vs. \$1.13M–\$1.48M), while `Binance` retains lowest `$100k` sweep slippage (`2.78 bps` vs. `3.38 bps` on `Hyperliquid`).

**Keywords:** Perpetual DEX, Market Making, Jupiter JLP, Hyperliquid HLP, Loss-Versus-Rebalancing (LVR), Oracle AMM vs. CLOB, Cross-Venue Arbitrage, Orderbook Microstructure

---

## 1. Introduction

Liquidity provision in decentralized perpetual futures has bifurcated into two sharply distinct market-microstructure paradigms. In **oracle-priced liquidity-pool perpetuals**—exemplified by Solana's `Jupiter Perpetuals (JLP)` vault holding \$531M–\$2.6B in underlying `SOL`, `ETH`, `WBTC`, and `USDC`—traders open leveraged positions at zero price impact against Pyth/Chainlink oracle marks, leaving passive LPs as the mandatory counterparty to both directional inventory and informed order flow. In **on-chain central limit order book (CLOB) perpetuals**—led by `Hyperliquid` and its protocol market-making vault `HLP` (\$135.5M equity)—liquidity providers post active limit quotes and manage inventory directly inside an orderbook matching engine comparable to centralized futures exchanges.

Standard protocol dashboards frequently conflate directional crypto appreciation (`JLP` price rises when `SOL`/`BTC` rally) with true market-making yield, or compare unhedged fee APYs without separating protocol revenue from adverse-selection leakage and cross-venue execution costs. Complementing companion work on cross-venue perpetual funding dispersion (`solana-perp-funding-econometrics`), staking-adjusted Covered Interest Parity (`solana-staking-cip`), and DEX execution-stack rent capture (`solana-dex-rent-capture`), this study conducts a comprehensive empirical audit of both liquidity models alongside live multi-venue CLOB depth across four major exchanges through **December 22, 2026**.

We test four formal hypotheses:

* **Hypothesis H1 (Index Beta Dominance & Fee-Volatility Elasticity):** *Headline returns of passive oracle pools (`Jupiter JLP`) are dominated by unhedged spot exposure to `SOL`, `ETH`, and `BTC`, while gross trading-fee yield increases strongly with realized underlying spot volatility.*
* **Hypothesis H2 (Hedging, Yield Dilution & Oracle Leakage vs. CLOB `HLP`):** *Removing directional spot beta slashes `JLP` drawdown severity relative to unhedged LPs, yet reveals severe TVL-scaling fee dilution and counter-party PnL leakage during volatile bear markets (`2026`), whereas active CLOB vault market-making (`Hyperliquid HLP`) compounds positive cumulative PnL without underlying spot beta.*
* **Hypothesis H3 (On-Chain CLOB Integration & Funding Dispersion):** *On-chain orderbook perpetuals (`Hyperliquid`) maintain near-unit hourly correlation with `Binance` futures ($r > 0.998$), while temporary basis divergences (`Hyperliquid - Binance`) rapidly mean-revert within `1–3` hours and mirror persistent funding-rate premia.*
* **Hypothesis H4 (Touch Spread Convergence vs. Deep Sweep Capacity):** *Across live L2 books, top on-chain CLOBs now match or undercut centralized exchanges (`Binance`, `Bybit`, `OKX`) on tight inside spreads and $\pm 5\text{ bps}$ touch depth, while centralized leaders still hold a modest edge on large sweep execution slippage.*

---

## 2. Data and Empirical Architecture

We build an open replication dataset directly from public APIs (`DeFiLlama`, `Hyperliquid Info API`, `Binance`, `Bybit`, `OKX`) containing four components:

1. **Oracle Pool (`JLP`) Daily & Weekly Panel (`2024-02-01` to `2026-12-21`):** `1,057` daily fee/TVL observations on `Jupiter Perpetuals`, `151` non-overlapping Sunday-to-Sunday (`W-SUN`) return weeks (`jlp_price` aligned cleanly to Binance spot closes, avoiding DeFiLlama intraday UTC snapshot boundary offsets), and matched daily `SOL`, `ETH`, and `BTC` klines.
2. **CLOB Vault (`Hyperliquid HLP`) & Venue TVL Panel (`2023-05-10` to `2026-12-22`):** Direct `vaultDetails` cumulative PnL and equity histories (`+$141.89M` net trading PnL on `0xdfc24b07...`) combined with DeFiLlama daily TVL and fee series (`hyperliquid-hlp`, `drift`).
3. **120-Day Cross-Venue 1-Hour Panel (`2,879` matched hours × `6` perps = `17,274` hourly observations):** Matched `Hyperliquid` and `Binance Futures` 1-hour close prices and 8-hour funding equivalents across `BTC`, `ETH`, `SOL`, `XRP`, `DOGE`, and `SUI`.
4. **Live Four-Venue L2 Microstructure (`80` snapshots × `8` coins):** Simultaneous L2 orderbooks across `Hyperliquid` (merging tick-level depth with `nSigFigs=4` aggregated depth for full $\pm 25\text{ bps}$ and `$100k` sweep coverage), `Binance`, `Bybit`, and `OKX` (properly scaled by `OKX` contract `ctVal`) across `BTC`, `ETH`, `SOL`, `HYPE`, `XRP`, `DOGE`, `SUI`, and `AVAX`.

---

## 3. Empirical Results

### 3.1 `JLP` Factor Replication, Volatility Fees, and Spot-Hedged Leakage (H1–H2)

Table 1 reports Newey-West HAC regressions quantifying `JLP`'s realized crypto basket exposure (Model 1), weekly spot-hedged excess alpha sensitivity (Model 2), and daily fee-APY volatility elasticity (Model 3).

| Model / Regression Specification | Variable | Coef | HAC SE | $t$-stat | $p$-value | $N$ | $R^2$ |
|---|---|---:|---:|---:|---:|---:|---:|
| **Model 1: Weekly `JLP` Index Replication** | `const` (weekly alpha) | +0.0031 | 0.0017 | +1.80 | 0.0721 | 151 | 0.7681 |
| Model 1: Weekly `JLP` Index Replication | `r_sol` | **+0.1957** | 0.0694 | **+2.82** | 0.0048 | 151 | 0.7681 |
| Model 1: Weekly `JLP` Index Replication | `r_eth` | **+0.1508** | 0.0378 | **+3.99** | 0.0001 | 151 | 0.7681 |
| Model 1: Weekly `JLP` Index Replication | `r_btc` | **+0.1753** | 0.0752 | **+2.33** | 0.0197 | 151 | 0.7681 |
| **Model 2: Weekly Hedged `JLP` (%) ~ Fee + Jump Var** | `const` | +0.2440 | 0.2436 | +1.00 | 0.3166 | 151 | 0.0165 |
| Model 2: Weekly Hedged `JLP` (%) ~ Fee + Jump Var | `fee_yield_w_pct` | -0.4334 | 0.5005 | -0.87 | 0.3865 | 151 | 0.0165 |
| Model 2: Weekly Hedged `JLP` (%) ~ Fee + Jump Var | `sol_rvar_w_pct` | +0.2420 | 0.1955 | +1.24 | 0.2157 | 151 | 0.0165 |
| **Model 3: Daily `JLP` Fee APY (%) ~ `|r_SOL|` (%)** | `const` | **15.4202** | 1.5529 | **+9.93** | 0.0000 | 1,057 | 0.1411 |
| **Model 3: Daily `JLP` Fee APY (%) ~ `|r_SOL|` (%)** | **`sol_abs_pct`** | **+3.2914** | 0.3634 | **+9.06** | 0.0000 | 1,057 | 0.1411 |

Empirically, `Jupiter JLP` loads with an aggregate crypto beta of **$0.5218$** (`0.1957 SOL + 0.1508 ETH + 0.1753 BTC`, all $p \le 0.020$, weekly $R^2 = 0.7681$), with the remaining ~`48%` anchored in stablecoin collateral. Daily protocol fee accrual (`0.75 × Fees / TVL`) is strongly convex in market turbulence: every `1%` absolute daily `SOL` spot swing adds **+3.29 percentage points** of annualized LP fee APY ($t = +9.06$, $p < 0.0001$, Figure 2A).

![Jupiter JLP Unhedged vs. Spot-Hedged Performance and Fee Yield Compression](../figures/fig1_jlp_replication_fee_dilution.png)

Crucially, however, separating spot beta from true fee capture reveals major structural evolution across 2024–2026 (Table 2 & Figure 1):

| Calendar Year | Weeks | Mean `JLP` TVL (\$M) | Gross Fee Yield (%) | Unhedged `JLP` CAGR (%) | Unhedged Sharpe | Unhedged MaxDD (%) | Spot-Hedged `JLP` CAGR (%) | Hedged Sharpe | Hedged MaxDD (%) | `HLP` TVL (\$M) | `HL` Daily Fees (\$k) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **2024** | 47 | 634.8 | **45.68** | +119.96 | 3.13 | -7.27 | **+33.55** | **1.33** | -12.64 | 408.6 | 1,553.0 |
| **2025** | 52 | **1,696.1** | 17.99 | +8.19 | 0.39 | -27.75 | **+15.10** | **1.06** | **-5.50** | 402.7 | **2,598.4** |
| **2026** | 52 | 766.9 | **13.25** | **-28.44** | -0.68 | **-34.23** | **+1.74** | **0.20** | -8.13 | 275.1 | **2,561.7** |

1. **TVL-Scaling Fee Compression & Unhedged Exposure (H1):** As `JLP` deposits nearly tripled to \$1,696.1M in 2025 (peaking above \$2.6B), annualized LP fee yields compressed from `45.68%` (`2024`) to `17.99%` (`2025`) and `13.25%` (`2026`). Unhedged LPs suffered `-27.75%` (`2025`) and `-34.23%` (`2026`) drawdowns (`-28.44%` CAGR in 2026), proving headline APY cannot compensate passive unhedged token risk.
2. **Hedged Leakage in Volatile Chop (H2):** Delta-hedging `JLP` via its replicating `SOL/ETH/BTC` index cuts 2025 drawdown by 80% (`-27.75% -> -5.50%`) and flips 2026 from `-28.44%` to `+1.74%`. Yet look at net fee capture efficiency: hedged `JLP` captured `73%` of gross fee yield in 2024 (`33.55% / 45.68%`) and `84%` in 2025 (`15.10% / 17.99%`), **but only `13%` (`+1.74%` vs. `13.25%` fees) in 2026**—an `-11.51 pp` annual drain from counter-party trader PnL and dynamic index rebalancing friction.
3. **CLOB Vault Resilience (`Hyperliquid HLP`):** Over May 2023–December 2026, Hyperliquid's delta-neutral CLOB vault `HLP` accumulated **+\$141.89M** net trading PnL on \$135.53M current vault equity (`8.31%` trailing APR, Figure 2B), even as Hyperliquid protocol daily fee revenue rose `65%` from \$1,553k/day (`2024`) to \$2,562k–\$2,598k/day (`2025–2026`).

![JLP Fee Volatility Surge vs. Hyperliquid HLP All-Time Equity Curve](../figures/fig2_jlp_volatility_and_hlp_vault.png)

---

### 3.2 120-Day Cross-Venue 1-Hour Price Discovery and Funding Premia (H3)

Table 3 evaluates 2,879 matched 1-hour close prices and 8-hour funding settlements comparing on-chain CLOB `Hyperliquid` against centralized leader `Binance Futures` across six tokens.

| Perpetual Pair | Hours | 1h Return Corr | Mean `HL - BNB` Basis (bps) | Basis Std (bps) | AR(1) $\lambda$ | HAC $t$-stat | Half-Life (hrs) | `HL` Fund (% p.a.) | `BNB` Fund (% p.a.) | Spread (% p.a.) | Fund Corr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`BTC`** | 2,879 | 0.9996 | +1.33 | 2.37 | -0.257 | -9.1 | **2.34** | 5.89 | 5.13 | +0.76 | 0.609 |
| **`ETH`** | 2,879 | 0.9996 | +1.58 | 2.82 | -0.241 | -11.9 | **2.51** | 6.29 | 2.11 | **+4.18** | 0.144 |
| **`SOL`** | 2,879 | 0.9993 | +1.26 | 2.75 | -0.466 | -13.7 | **1.10** | 6.42 | 4.23 | +2.19 | 0.404 |
| **`XRP`** | 2,879 | 0.9990 | +1.68 | 3.51 | -0.421 | -17.3 | **1.27** | 8.58 | 6.84 | +1.74 | 0.101 |
| **`DOGE`** | 2,879 | 0.9985 | +2.28 | 4.46 | -0.454 | -16.9 | **1.15** | 5.83 | 5.49 | +0.34 | 0.745 |
| **`SUI`** | 2,879 | 0.9983 | +2.53 | 5.77 | -0.475 | -20.4 | **1.07** | 7.25 | 2.61 | **+4.64** | 0.206 |

Two cross-market price-discovery regularities stand out (Figure 3):
- **Tight Arbitrage Integration:** 1-hour returns co-move at $r = 0.9983\text{–}0.9996$, and hourly `HL - Binance` price deviations mean-revert decisively in all six assets ($t = -9.1$ to $-20.4$, $p < 10^{-18}$) with half-lives of just **`1.07` to `2.51` hours**.
- **Retail-Tilted Funding Premia:** `Hyperliquid` trades at a persistent `+1.26` to `+2.53 bps` spot-index basis premium paired with elevated annualized long-skewed funding (`+4.18%` on `ETH`, `+4.64%` on `SUI`, `+2.19%` on `SOL`), reflecting stronger retail directional demand and higher Hyperliquid 1-hour clamping intervals relative to `Binance`.

![120-Day 1h Perpetual Basis Reversion and Funding Dispersion](../figures/fig3_1h_basis_and_funding_dispersion.png)

---

### 3.3 Live Four-Venue L2 Orderbook Liquidity Audit (H4)

Table 4 reports simultaneous average inside bid-ask spreads, aggregated $\pm 5\text{ bps}$ and $\pm 25\text{ bps}$ USD depth, and `$100k` market-sweep VWAP slippage across 80 L2 book snapshots covering eight perpetual pairs on `Hyperliquid`, `Binance`, `Bybit`, and `OKX`.

| Venue | Mean Touch Spread (bps) | Mean $\pm 5\text{ bps}$ Depth (\$k) | Mean $\pm 25\text{ bps}$ Depth (\$k) | Mean `$100k` Slippage (bps) | `BTC` Spread / `$100k` Slip | `SOL` Spread / `$100k` Slip | `HYPE` Spread / `$100k` Slip |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`Hyperliquid` (On-Chain CLOB)** | **0.33** | **1,977.1** | **16,988.3** | 3.38 | `0.22 / 0.37` | **`0.17 / 1.63`** | `0.20 / 4.46` |
| **`Binance` (CEX Leader)** | 1.13 | 1,478.5 | 7,740.7 | **2.78** | `0.02 / 0.18` | `1.74 / 1.46` | **`0.15 / 3.63`** |
| **`Bybit` (CEX)** | 1.13 | 1,131.7 | 3,285.3 | 3.87 | `0.02 / 0.27` | `1.74 / 2.26` | `0.15 / 4.24` |
| **`OKX` (CEX)** | 1.16 | 1,296.7 | 4,032.1 | 3.83 | **`0.02 / 0.14`** | `1.74 / 0.87` | `0.46 / 6.57` |

On touch liquidity (`Figure 4`), `Hyperliquid` has overtaken centralized exchanges on sub-tick quotes across mid-cap and Solana/L1 perps: its 8-pair mean touch spread (`0.33 bps`) is roughly $3.4\times$ tighter than centralized tick grids (`1.13–1.16 bps`, e.g., `0.17 bps` on `SOL` vs. `1.74 bps` on Binance/Bybit/OKX), supported by \$10.35M `BTC` and \$4.36M `ETH` depth within $\pm 5\text{ bps}$. For `$100k` market orders, `Binance` still preserves lowest aggregate execution cost (`2.78 bps`), while `Hyperliquid` (`3.38 bps`) outperforms both `OKX` (`3.83 bps`) and `Bybit` (`3.87 bps`).

![Live Four-Venue L2 Spreads and $100k Execution Slippage](../figures/fig4_l2_microstructure_4venues.png)

---

## 4. Limitations and Conclusion

Two data caveats apply cleanly: (1) `coins.llama.fi` historical daily `JLP` NAV quotes carry asynchronous UTC snapshot clocks that dampen daily $R^2$ (`0.46` vs. `0.77` at exact Sunday weekly closes); weekly aggregation eliminates daily clock noise cleanly; (2) `Hyperliquid`'s fine L2 book (`nSigFigs=5`) caps at 20 levels, requiring merged `nSigFigs=4` buckets to capture $\pm 25\text{ bps}$ and `$100k` depth consistently.

Economically, our evidence proves that passive oracle AMM pools (`Jupiter JLP`) bundle disguised crypto beta (`0.52`) alongside cyclical fee income (`45.7% -> 13.3%` as TVL scaled), losing `87%` of accrued fees to counter-party wins and rebalancing friction in `2026`. By contrast, active on-chain CLOB market-making (`Hyperliquid HLP`, `+$141.9M` PnL) and tight orderbook integration (`0.33 bps` touch spreads, `1.1–2.5h` basis half-lives) demonstrate that decentralized perpetual orderbooks have reached institutional CEX execution parity.

---

## References

- Milionis, J., Moallemi, C. C., Roughgarden, T., & Zhang, A. L. (2022). Automated market making and loss-versus-rebalancing. *arXiv:2208.06046*.
- Hasbrouck, J. (1995). One security, many markets: Determining the contributions to price discovery. *Journal of Finance*, 50(4), 1175–1199.
- Lam, T. L. (2026a). Funding-rate dispersion and basis dynamics across centralised and on-chain perpetual futures: Evidence from Solana. *Working Paper*.
- Lam, T. L. (2026b). Who captures the on-chain rent? Fat protocols vs. thin apps across \$3.4 trillion in Solana execution-stack flows. *Working Paper*.
