import time
from statistics import median
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from api.main import analyze, cache

TEST_TICKERS = ["TCS.NS", "INFY.NS", "RELIANCE.NS", "HDFCBANK.NS", "ITC.NS"]

def main():
    cold_latencies = []
    warm_latencies = []
    valid_schemas = 0

    for ticker in TEST_TICKERS:
        t0 = time.perf_counter()
        res = analyze(ticker)
        cold_latencies.append(round((time.perf_counter() - t0) * 1000))
        if {"summary", "sentiment", "bull_case", "bear_case", "risk_score"}.issubset(res["memo"].keys()):
            valid_schemas += 1

    for ticker in TEST_TICKERS:
        t0 = time.perf_counter()
        analyze(ticker)
        warm_latencies.append(round((time.perf_counter() - t0) * 1000))

    print("\n=== Market Insight Eval Report ===")
    print(f"Tickers tested      : {len(TEST_TICKERS)}")
    print(f"Schema pass rate    : {valid_schemas}/{len(TEST_TICKERS)} ({valid_schemas/len(TEST_TICKERS)*100:.0f}%)")
    print(f"Median cold latency : {median(cold_latencies)} ms")
    print(f"Median cache latency: {median(warm_latencies)} ms")
    print(f"Cache stats         : {cache.stats()}")

if __name__ == "__main__":
    main()