from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from agent_graph import run_agent_analysis
from cache_store import TTLCache

app = FastAPI(title="Market Insight API", version="1.0.0")
cache = TTLCache(default_ttl_seconds=900)  # 15-minute cache
STATIC_INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def serve_ui():
    return FileResponse(STATIC_INDEX)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats")
def stats():
    return cache.stats()


@app.get("/analyze/{ticker}")
def analyze(ticker: str):
    key = ticker.strip().upper()
    if not key:
        raise HTTPException(status_code=400, detail="Ticker cannot be empty.")

    cached = cache.get(key)
    if cached:
        return {**cached, "cached": True}

    try:
        result = run_agent_analysis(key)
    except ValueError as err:
        raise HTTPException(status_code=404, detail=str(err)) from err
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err)) from err

    cache.set(key, result)
    return {**result, "cached": False}


@app.get("/portfolio")
def portfolio_stress_test(
    tickers: str = Query(..., description="Comma-separated NSE tickers, e.g. TCS.NS,INFY.NS,RELIANCE.NS")
):
    symbols = [t.strip().upper() for t in tickers.split(",") if t.strip()][:5]
    if not symbols:
        raise HTTPException(status_code=400, detail="Provide 1 to 5 tickers separated by commas.")

    results = []
    errors = []
    for sym in symbols:
        try:
            results.append(analyze(sym))
        except HTTPException as err:
            errors.append({"ticker": sym, "error": err.detail})

    if not results:
        raise HTTPException(status_code=400, detail={"message": "No valid tickers analyzed.", "errors": errors})

    avg_risk = round(sum(r["memo"]["risk_score"] for r in results) / len(results), 2)
    sentiment_counts = {"bullish": 0, "neutral": 0, "bearish": 0}
    for r in results:
        sentiment_counts[r["memo"]["sentiment"]] += 1

    highest_risk = max(results, key=lambda r: r["memo"]["risk_score"])

    return {
        "tickers_analyzed": [r["ticker"] for r in results],
        "average_risk_score": avg_risk,
        "sentiment_breakdown": sentiment_counts,
        "highest_risk_stock": {
            "ticker": highest_risk["ticker"],
            "risk_score": highest_risk["memo"]["risk_score"],
            "sentiment": highest_risk["memo"]["sentiment"],
        },
        "items": results,
        "errors": errors,
    }