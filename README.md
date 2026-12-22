# Decentralized Perpetual Market-Making: Oracle Pools (`Jupiter JLP`), CLOB Vaults (`Hyperliquid HLP`), and 4-Venue Orderbook Execution

**Paper #12** · By **Dr. Tsz Leung Lam** (*Independent Researcher, Hong Kong*)  
Full working paper: [`paper/PAPER.md`](paper/PAPER.md) · Typeset PDF: [`paper/PAPER.pdf`](paper/PAPER.pdf) · arXiv source: [`paper/arxiv/arxiv_submission.tar.gz`](paper/arxiv/arxiv_submission.tar.gz)

## Key Empirical Findings
- **`Jupiter JLP` Factor Decomposition (`151` Weeks, Feb 2024–Dec 2026):** `JLP` carries `0.522` composite spot crypto beta (`0.196 SOL + 0.151 ETH + 0.175 BTC`, all $p \le 0.020$, $R^2 = 0.7681$). Daily gross fee APY surges `+3.29 pp` per `1%` `|ΔSOL|` ($t = +9.06$, $p < 0.0001$), yet unhedged LPs endured `-34.23%` MaxDD in 2026.
- **TVL Dilution & Hedged Fee Leakage:** As `JLP` TVL surged (`$635M -> $1,696M`), gross fee yield compressed (`45.68% -> 13.25%`), and spot-hedged `JLP` alpha dropped from `+33.55%` (`2024`) to `+1.74%` (`2026` — losing `87%` of fees to trader PnL and rebalancing). Meanwhile, `Hyperliquid HLP` accumulated **`+$141.89M` net PnL** (`8.31%` trailing APR) without spot beta.
- **120-Day 1h Cross-Venue Integration (`17,274` Bars):** `Hyperliquid` co-moves with `Binance` at `r = 0.9983–0.9996`, with temporary basis shocks mean-reverting at $t = -9.1$ to $-20.4$ (`1.07–2.51` hour half-lives) alongside `+0.34%..+4.64%` p.a. funding spreads.
- **4-Venue L2 Microstructure (`80` Book Snapshots):** `Hyperliquid` achieves `0.33 bps` mean touch spread across `8` perps (vs. `1.13–1.16 bps` on `Binance`, `Bybit`, `OKX`), while `Binance` holds tightest `$100k` sweep slippage (`2.78 bps` vs. `3.38 bps` `HL`, `3.83 bps` `OKX`, `3.87 bps` `Bybit`).

## Reproducibility
```bash
pip install -r requirements.txt
python scripts/01_fetch_all_data.py
python run_all.py
pytest -v
```
