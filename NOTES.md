# Market Insight — Build Log

## Day 1 — 2026-12-19
- **Built:** `day1_technicals.py` to pull 6 months of live NSE stock data using `yfinance` and compute 20-day EMA and 14-day RSI.
- **What I learned:**
  - `.NS` tickers (like `TCS.NS`, `INFY.NS`, `RELIANCE.NS`) fetch stocks from India's NSE in INR; `.BO` is for BSE.
  - EMA tracks recent trend direction by weighting recent closing prices more heavily.
  - RSI (0–100) measures momentum (above 70 = overbought, below 30 = oversold).
- **Gotcha solved:** Installed `yfinance` + `pandas` inside `venv`, added `.gitignore` (`venv/`, `.vscode/`, `__pycache__/`), and pushed first commit to GitHub.
- **Next task (Day 2):** Add MACD, handle invalid ticker inputs cleanly, and refactor into `data_tools.py`.