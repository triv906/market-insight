# Market Insight — Agentic Financial Analyst (NSE/BSE)

An end-to-end AI research assistant that combines Python-computed technical indicators (`yfinance`), multi-source news retrieval (Google News RSS + Yahoo Finance fallback), and a LangGraph multi-node pipeline (Groq `openai/gpt-oss-120b`) to produce structured, cited equity memos and a Portfolio Stress Test.

## Features
- **Deterministic Technical Analysis:** EMA-20, RSI-14, and MACD computed in Python (zero LLM math hallucination).
- **Resilient News Pipeline:** Google News RSS (`en-IN`) with automatic `yfinance` fallback on rate limits.
- **LangGraph Orchestration:** Stateful pipeline (`fetch_technicals → fetch_news → synthesize`) with execution trace.
- **TTL Caching:** 15-minute cache tracking live hit/miss rates.
- **Portfolio Stress Test:** Compare up to 5 NSE stocks for average risk score, sentiment breakdown, and highest-risk alert.
- **Evaluation Script:** Benchmarks schema validity, cold latency, and warm cache latency (`evals/run_eval.py`).

## Run Locally
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your GROQ_API_KEY inside .env
uvicorn api.main:app --reload