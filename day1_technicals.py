import yfinance as yf
import pandas as pd

def fetch_stock_data(ticker: str,period: str="6mo")-> pd.DataFrame:
  stock =yf.Ticker(ticker)
  df=stock.history(period=period)

  if df.empty:
    raise ValueError(f"No data found for ticker:{ticker}")

  return df[["Open","High","Low","Close","Volume"]]

def add_ema(df:pd.DataFrame,span:int=20) -> pd.Series:
  return df["Close"].ewm(span=span,adjust=False).mean()

def add_rsi(df:pd.DataFrame,window:int=14) -> pd.Series:
  delta=df["Close"].diff()

  gain=delta.clip(lower=0)
  loss=-delta.clip(upper=0)

  avg_gain=gain.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
  avg_loss=loss.ewm(alpha=1/window, min_periods=window, adjust=False).mean()

  rs=avg_gain/avg_loss.replace(0,float("nan"))
  rsi=100-(100/(1+rs))

  if __name__=="__main__":
    ticker="TCS.NS"
    df=fetch_stock_data(ticker,period="6mo")

    df["EMA_20"]=add_ema(df,span=20)
    df["RSI_14"]=add_rsi(df,window=14)

    latest=df.iloc[-1]
  print(f"\n--- {ticker} Latest Snapshot ({df.index[-1].date()}) ---")
  print(f"Close Price: ₹{latest['Close']:.2f}")
  print(f"20-day EMA  : ₹{latest['EMA_20']:.2f}")
  print(f"14-day RSI  : {latest['RSI_14']:.2f}")

  trend = "Above EMA (short-term bullish)" if latest["Close"] > latest["EMA_20"] else "Below EMA (short-term cautious)"
  print(f"Trend Clue  : {trend}\n")

  print("Last 5 trading days:")
  print(df[["Close", "Volume", "EMA_20", "RSI_14"]].tail(5).round(2)) 