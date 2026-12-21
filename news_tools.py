import urllib.parse
import urllib.request
import ssl
import certifi
import xml.etree.ElementTree as ET


def fetch_stock_news(ticker: str, max_items: int = 5) -> list[dict]:
    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        raise ValueError("Ticker cannot be empty.")

    # Turn "TCS.NS" into "TCS NSE stock" for cleaner Indian market headlines
    company_symbol = clean_ticker.replace(".NS", "").replace(".BO", "")
    query = urllib.parse.quote(f"{company_symbol} NSE stock")
    url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(req, timeout=10, context=ssl_context) as response:
            xml_data = response.read()
    except Exception as exc:
        raise RuntimeError(f"Failed to fetch news for '{clean_ticker}': {exc}") from exc

    root = ET.fromstring(xml_data)
    articles = []

    for item in root.findall(".//item")[:max_items]:
        title = item.findtext("title", default="").strip()
        link = item.findtext("link", default="").strip()
        pub_date = item.findtext("pubDate", default="").strip()

        if title and link:
            articles.append(
                {
                    "title": title,
                    "link": link,
                    "published": pub_date,
                }
            )

    return articles


if __name__ == "__main__":
    symbol = input("Enter NSE ticker (e.g., TCS.NS): ")
    try:
        news = fetch_stock_news(symbol, max_items=5)
        if not news:
            print("No recent headlines found.")
        else:
            print(f"\nLatest headlines for {symbol.strip().upper()}:")
            for i, article in enumerate(news, start=1):
                print(f"{i}. {article['title']}")
                print(f"   {article['published']} | {article['link']}\n")
    except (ValueError, RuntimeError) as err:
        print(f"\n[Error] {err}")