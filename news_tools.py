import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import certifi
import yfinance as yf


def _fetch_google_rss(clean_ticker: str, max_items: int) -> list[dict]:
    company_symbol = clean_ticker.replace(".NS", "").replace(".BO", "")
    query = urllib.parse.quote(f"{company_symbol} NSE stock")
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    ssl_context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(req, timeout=8, context=ssl_context) as response:
        xml_data = response.read()

    root = ET.fromstring(xml_data)
    articles = []
    for item in root.findall(".//item")[:max_items]:
        title = item.findtext("title", default="").strip()
        link = item.findtext("link", default="").strip()
        pub_date = item.findtext("pubDate", default="").strip()
        if title and link:
            articles.append({"title": title, "link": link, "published": pub_date, "source": "Google News"})
    return articles


def _fetch_yfinance_news(clean_ticker: str, max_items: int) -> list[dict]:
    raw_items = yf.Ticker(clean_ticker).news or []
    articles = []
    for item in raw_items[:max_items]:
        content = item.get("content") if isinstance(item.get("content"), dict) else item
        title = (content.get("title") or "").strip()
        link = (
            (content.get("canonicalUrl") or {}).get("url")
            if isinstance(content.get("canonicalUrl"), dict)
            else content.get("link") or ""
        ).strip()
        pub_date = str(content.get("pubDate") or content.get("providerPublishTime") or "")
        if title and link:
            articles.append({"title": title, "link": link, "published": pub_date, "source": "Yahoo Finance"})
    return articles


def fetch_stock_news(ticker: str, max_items: int = 5) -> list[dict]:
    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        raise ValueError("Ticker cannot be empty.")

    try:
        articles = _fetch_google_rss(clean_ticker, max_items)
        if articles:
            return articles
    except Exception:
        pass

    try:
        return _fetch_yfinance_news(clean_ticker, max_items)
    except Exception:
        return []