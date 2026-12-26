import json
import os
import time
from typing import Literal, TypedDict

from dotenv import load_dotenv
from groq import Groq
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from data_tools import get_technicals
from news_tools import fetch_stock_news

load_dotenv()


class StockMemo(BaseModel):
    ticker: str
    summary: str = Field(description="2-3 sentence overview grounded in technicals and news.")
    sentiment: Literal["bullish", "neutral", "bearish"]
    bull_case: list[str]
    bear_case: list[str]
    risk_score: int = Field(ge=1, le=10)
    sources: list[str]


class AnalystState(TypedDict, total=False):
    ticker: str
    technicals: dict
    news: list[dict]
    memo: dict
    trace: list[str]


def technicals_node(state: AnalystState) -> dict:
    t0 = time.perf_counter()
    data = get_technicals(state["ticker"])
    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "technicals": data,
        "trace": [*state.get("trace", []), f"technicals: {data['ticker']} ({ms} ms)"],
    }


def news_node(state: AnalystState) -> dict:
    t0 = time.perf_counter()
    articles = fetch_stock_news(state["ticker"], max_items=5)
    ms = int((time.perf_counter() - t0) * 1000)
    label = f"{len(articles)} headlines ({articles[0]['source']})" if articles else "0 headlines (fallback)"
    return {
        "news": articles,
        "trace": [*state.get("trace", []), f"news: {label} ({ms} ms)"],
    }


def synthesis_node(state: AnalystState) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GROQ_API_KEY in .env file.")

    model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    technicals = state["technicals"]
    news = state.get("news", [])

    news_text = "\n".join(
        f"- {item['title']} | URL: {item['link']}" for item in news
    ) or "No recent headlines available; base analysis strictly on technical indicators."

    prompt = f"""
You are an objective Indian equity research assistant.
Analyze {technicals['ticker']} using ONLY the data below. Do not invent numbers.
Return valid JSON matching this exact schema:
{{
  "ticker": "{technicals['ticker']}",
  "summary": "2-3 factual sentences",
  "sentiment": "bullish" | "neutral" | "bearish",
  "bull_case": ["point 1", "point 2"],
  "bear_case": ["point 1", "point 2"],
  "risk_score": 1-10 integer,
  "sources": ["url1", "url2"]
}}

Technical Data (Python-computed):
{json.dumps(technicals, indent=2)}

Recent News:
{news_text}
"""
    t0 = time.perf_counter()
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "Return only valid JSON. Never fabricate figures or URLs."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        reasoning_effort="low",
        max_completion_tokens=2048,
    )
    memo = StockMemo.model_validate_json(response.choices[0].message.content)
    ms = int((time.perf_counter() - t0) * 1000)

    return {
        "memo": memo.model_dump(),
        "trace": [*state.get("trace", []), f"synthesis: {model_name} ({ms} ms)"],
    }


def build_graph():
    workflow = StateGraph(AnalystState)
    workflow.add_node("fetch_technicals", technicals_node)
    workflow.add_node("fetch_news", news_node)
    workflow.add_node("synthesize", synthesis_node)

    workflow.add_edge(START, "fetch_technicals")
    workflow.add_edge("fetch_technicals", "fetch_news")
    workflow.add_edge("fetch_news", "synthesize")
    workflow.add_edge("synthesize", END)
    return workflow.compile()


analyst_graph = build_graph()


def run_agent_analysis(ticker: str) -> dict:
    clean_ticker = ticker.strip().upper()
    t0 = time.perf_counter()
    result = analyst_graph.invoke({"ticker": clean_ticker, "trace": []})
    total_ms = int((time.perf_counter() - t0) * 1000)
    return {
        "ticker": clean_ticker,
        "technicals": result["technicals"],
        "news": result.get("news", []),
        "memo": result["memo"],
        "trace": result.get("trace", []),
        "latency_ms": total_ms,
    }
