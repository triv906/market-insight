import yfinance as yf
import pandas as pd


def fetch_stock_data(ticker: str, period: str = "6mo") -> pd.DataFrame:
    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        raise ValueError("Ticker cannot be empty.")

    try:
        df = yf.Ticker(clean_ticker).history(period=period)
    except Exception as exc:
        raise RuntimeError(f"Failed to fetch data for '{clean_ticker}': {exc}") from exc

    if df.empty:
        raise ValueError(
            f"No data found for '{clean_ticker}'. Try an NSE symbol like TCS.NS or INFY.NS."
        )

    if len(df) < 35:
        raise ValueError(
            f"Not enough trading days for '{clean_ticker}' ({len(df)} rows). Use period='6mo' or longer."
        )

    return df[["Open", "High", "Low", "Close", "Volume"]]


def add_ema(df: pd.DataFrame, span: int = 20) -> pd.Series:
    return df["Close"].ewm(span=span, adjust=False).mean()


def add_rsi(df: pd.DataFrame, window: int = 14) -> pd.Series:
    delta = df["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))
    return 100 - (100 / (1 + rs))


def add_macd(
    df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9
) -> pd.DataFrame:
    ema_fast = df["Close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["Close"].ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line

    return pd.DataFrame(
        {"MACD": macd_line, "MACD_Signal": signal_line, "MACD_Hist": histogram},
        index=df.index,
    )


def get_technicals(ticker: str, period: str = "6mo") -> dict:
    clean_ticker = ticker.strip().upper()
    df = fetch_stock_data(clean_ticker, period=period)

    df["EMA_20"] = add_ema(df, span=20)
    df["RSI_14"] = add_rsi(df, window=14)
    macd_df = add_macd(df)
    df = pd.concat([df, macd_df], axis=1)

    latest = df.iloc[-1]
    trend = "bullish" if latest["Close"] > latest["EMA_20"] else "bearish"
    momentum = "rising" if latest["MACD_Hist"] > 0 else "cooling"

    return {
        "ticker": clean_ticker,
        "date": str(df.index[-1].date()),
        "close": round(float(latest["Close"]), 2),
        "ema_20": round(float(latest["EMA_20"]), 2),
        "rsi_14": round(float(latest["RSI_14"]), 2),
        "macd": round(float(latest["MACD"]), 2),
        "macd_signal": round(float(latest["MACD_Signal"]), 2),
        "macd_hist": round(float(latest["MACD_Hist"]), 2),
        "trend": trend,
        "momentum": momentum,
    }


if __name__ == "__main__":
    symbol = input("Enter NSE ticker (e.g., TCS.NS): ")
    try:
        summary = get_technicals(symbol)
        print("\nTechnical Summary:")
        for key, value in summary.items():
            print(f"  {key:12}: {value}")
    except (ValueError, RuntimeError) as err:
        print(f"\n[Error] {err}")