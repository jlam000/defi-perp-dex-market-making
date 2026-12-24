# Decentralized Perpetual Market-Making: Oracle Pools (`Jupiter JLP`), CLOB Vaults (`Hyperliquid HLP`), and Cross-Venue Orderbook Execution

[![CI Tests](https://github.com/jlam000/defi-perp-dex-market-making/actions/workflows/ci.yml/badge.svg)](https://github.com/jlam000/defi-perp-dex-market-making/actions/workflows/ci.yml)

**Dr. Tsz Leung Lam** · Independent Researcher, Hong Kong · JEL Classification: `G12, G13, G14, G23`

* **Working Paper:** [`paper/PAPER.md`](paper/PAPER.md) | [`paper/PAPER.pdf`](paper/PAPER.pdf) | [`arXiv Source (.tar.gz)`](paper/arxiv/arxiv_submission.tar.gz)

## Core Empirical Results

1. **Oracle Pool Beta (`0.52`) & Realizable Funding-Adjusted Deterioration:** `Jupiter JLP` loads `0.196 SOL + 0.151 ETH + 0.175 BTC` (*R*² = `0.768`), with fee APY surging `+3.29 pp` per `1%` daily `|ΔSOL|` (*t* = `+9.06`). Incorporating actual short-perp hedge carry (`+6.69%` `2024` -> `+0.92%` `2026`) minus `5 bps/wk` rebalancing friction, net realizable hedged `JLP` fell from **+39.21%** (`1.52` Sharpe, `2024`) to **+0.04% (`0.06` Sharpe, `2026`)**—as shrinking fees (`45.7% -> 13.3%`), rebalancing drag, and trader PnL leakage (`t = -1.62` on `|SOL jump|`) erased `100%` of carry.
2. **`Hyperliquid HLP` Neutrality & Counter-Cyclical Crisis Alpha:** Across `79` bi-weekly periods (`2024–2026`; `+$141.89M` cumulative PnL), `HLP` exhibits zero spot betas (*p* > `0.24`), `+0.419%` bi-weekly alpha (*t* = `+2.00`), and **+36.52% annualized returns (`100.0%` win rate, 12/12)** during Top-15% BTC crash-volatility windows vs. `41.7%` win rate for hedged `JLP`.
3. **1h VECM Hasbrouck IS & Funding Arbitrage Frontier (`17,244` 1h bars, `2,160` 8h funding resets):** `Hyperliquid` and `Binance` co-move at *r* = `0.9983–0.9996` with `49.7%–50.1%` symmetric Hasbrouck Information Shares and `1.08–2.52h` basis half-lives (*t* = `-9.0` to `-20.3`). Fast 24h funding switching loses `-16.6%` to `-29.1%` net APR after `12 bps` turnover, whereas static 120-day carry earns `+0.60%` to `+2.81%` net (`ETH`).
4. **Live Four-Venue L2 Size-Slippage Crossover (`$10k -> $500k`):** Across `80` balanced snapshots (`8` perps), `Binance` holds lower slippage at `$10k–$100k` (`2.82 vs. 3.33 bps`), whereas `Hyperliquid` posts tighter touch spreads (`0.33 vs. 1.09 bps`), `1.73x` deeper `±5 bps` depth (`$1,980.6k` vs. `$1,145.5k`), and **undercuts all three CEXs at `$500k` sweep execution (`8.31 vs. 8.73–11.90 bps`)**.
5. **October 10, 2025 Systemic Liquidation Cascade Event Study:** During the Oct 10 crash (`BTC -7.3%`, `SOL -14.7%`), `Jupiter JLP` dropped `-8.27%` (`-$274.4M` / `-13.4%` TVL despite a `7.37×` fee spike to `$9.94M`), whereas **`Hyperliquid HLP` captured `+$41.44M` in liquidation-backstop PnL (`+9.70%` 14d return, `29.2%` of all-time HLP PnL)** and attracted **`+$174.8M` (`+45.3%`) in flight-to-quality TVL inflows** within six days.

## Quickstart

```bash
pip install -r requirements.txt
python run_all.py
pytest -v
```
