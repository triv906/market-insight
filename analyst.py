import json
import os
from typing import Literal

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field

from data_tools import get_technicals
from news_tools import fetch_stock_news

load_dotenv()


class StockMemo(BaseModel):
    ticker: str
    summary: str = Field(description="2-3 sentence overview combining technicals and news.")
    sentiment: Literal["bullish", "neutral", "bearish"]
    bull_case: list[str] = Field(description="2-3 concise positive points grounded in the input data.")
    bear_case: list[str] = Field(description="2-3 concise risks or negative points grounded in the input data.")
    risk_score: int = Field(ge=1, le=10, description="1 = low risk, 10 = very high risk.")
    sources: list[str] = Field(description="URLs of news headlines used in this analysis.")


def analyze_stock(ticker: str) -> StockMemo:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GROQ_API_KEY in .env file.")

    # Step 1: Gather deterministic market numbers + recent headlines
    technicals = get_technicals(ticker)
    try:
        news = fetch_stock_news(ticker, max_items=5)
    except RuntimeError as err:
        print(f"[Warning] {err} — continuing with technical data only.")
        news = []

    news_text = "\n".join(
        f"- {item['title']} ({item['published']}) | URL: {item['link']}"
        for item in news
    ) or "No recent headlines found."

    # Step 2: Ask the LLM to synthesize ONLY from the provided data
    prompt = f"""
You are an objective Indian equity research assistant.
Analyze {technicals['ticker']} using ONLY the data below. Do not invent numbers.
Return valid JSON matching this exact schema:
{{
  "ticker": "{technicals['ticker']}",
  "summary": "2-3 sentences",
  "sentiment": "bullish" | "neutral" | "bearish",
  "bull_case": ["point 1", "point 2"],
  "bear_case": ["point 1", "point 2"],
  "risk_score": 1-10 integer,
  "sources": ["url1", "url2"]
}}

Technical Data (computed by Python):
{json.dumps(technicals, indent=2)}

Recent News Headlines:
{news_text}
"""

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": "Return only valid JSON. Be factual and concise."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )

    raw_json = response.choices[0].message.content
    return StockMemo.model_validate_json(raw_json)


if __name__ == "__main__":
    symbol = input("Enter NSE ticker (e.g., TCS.NS): ")
    try:
        memo = analyze_stock(symbol)
        print("\n=== AI Stock Memo ===")
        print(json.dumps(memo.model_dump(), indent=2))
        print("\nNote: For educational/research purposes only — not financial advice.")
    except Exception as err:
        print(f"\n[Error] {err}")