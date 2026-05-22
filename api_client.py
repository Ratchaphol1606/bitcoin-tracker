import requests
import yfinance as yf
import pandas as pd

def get_btc_price():
    """Fetches the current BTC/USDT price from Binance."""
    url = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        return float(data['price'])
    except Exception as e:
        print(f"Error fetching BTC price: {e}")
        return None

def get_intermarket_data():
    """Fetches DXY and US10Y data using yfinance."""
    try:
        # DXY (DX-Y.NYB) and US10Y (^TNX)
        tickers = yf.Tickers("DX-Y.NYB ^TNX")
        dxy = tickers.tickers["DX-Y.NYB"].fast_info['last_price']
        us10y = tickers.tickers["^TNX"].fast_info['last_price']
        return {"DXY": dxy, "US10Y": us10y}
    except Exception as e:
        print(f"Error fetching intermarket data: {e}")
        return {"DXY": None, "US10Y": None}

def get_btc_history(period="30d", interval="1h"):
    """Fetches historical BTC data for ATR and Regime calculation."""
    try:
        btc = yf.Ticker("BTC-USD")
        hist = btc.history(period=period, interval=interval)
        return hist
    except Exception as e:
        print(f"Error fetching BTC history: {e}")
        return None

if __name__ == "__main__":
    price = get_btc_price()
    intermarket = get_intermarket_data()
    if price:
        print(f"Current BTC Price: ${price:,.2f}")
    print(f"DXY: {intermarket['DXY']}")
    print(f"US10Y: {intermarket['US10Y']}%")
