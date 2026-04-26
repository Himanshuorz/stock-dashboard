from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import yfinance as yf
from pathlib import Path
import logging
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def safe_float(value, decimals=2):
    """Convert value to float, returning None for NaN/Inf values"""
    try:
        v = float(value)
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, decimals)
    except (TypeError, ValueError):
        return None


def generate_mock_data(symbol, days=365):
    """Generate deterministic fallback data when live data is unavailable."""
    rng = np.random.default_rng(abs(hash(symbol)) % (2**32))
    dates = pd.bdate_range(end=datetime.now().date(), periods=days)
    base_price = 1200 + (sum(ord(c) for c in symbol) % 400)
    diffs = rng.normal(loc=0.0, scale=1.5, size=len(dates)).cumsum()
    close = np.maximum(10, base_price + diffs)
    open_ = close + rng.normal(0, 1.5, size=len(dates))
    high = np.maximum(open_, close) + np.abs(rng.normal(0, 2.0, size=len(dates)))
    low = np.minimum(open_, close) - np.abs(rng.normal(0, 2.0, size=len(dates)))
    volume = np.maximum(10000, (rng.normal(2_000_000, 600_000, len(dates))).astype(int))

    data = pd.DataFrame({
        'date': dates,
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
    })
    data['date'] = pd.to_datetime(data['date'])
    return data


app = FastAPI(title="Stock Market Dashboard", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STOCKS = {
    "RELIANCE.NS": "Reliance Industries",
    "TCS.NS": "Tata Consultancy Services",
    "INFY.NS": "Infosys",
    "HDFCBANK.NS": "HDFC Bank",
    "ICICIBANK.NS": "ICICI Bank",
    "HINDUNILVR.NS": "Hindustan Unilever",
    "ITC.NS": "ITC Limited",
    "SBIN.NS": "State Bank of India",
    "BHARTIARTL.NS": "Bharti Airtel",
    "WIPRO.NS": "Wipro",
    "LT.NS": "Larsen & Toubro",
    "MARUTI.NS": "Maruti Suzuki",
}

cache = {}
cache_time = {}

def fetch_data(symbol, days=365):
    """Get stock data from yfinance, with a fallback to mock data if live data is unavailable."""
    cache_key = f"{symbol}_{days}"
    
    # Check cache
    if cache_key in cache:
        age = (datetime.now() - cache_time[cache_key]).seconds / 3600
        if age < 1:  # 1 hour cache
            return cache[cache_key].copy()
    
    try:
        end = datetime.now()
        start = end - timedelta(days=days)
        ticker = yf.Ticker(symbol)
        data = ticker.history(start=start, end=end)

        if data.empty:
            raise ValueError(f"No data for {symbol}")

    except Exception as e:
        logger.warning(f"Live data unavailable for {symbol}, using fallback: {e}")
        data = generate_mock_data(symbol, days)
    
    # Process data
    data = data.reset_index()
    data.columns = [c.lower().replace(' ', '_') for c in data.columns]
    
    # Handle NaN values
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        if col in data.columns:
            data[col] = data[col].ffill()
            data[col] = data[col].bfill()
    
    # Basic metrics
    data['return_pct'] = ((data['close'] - data['open']) / data['open']) * 100
    data['ma7'] = data['close'].rolling(7, min_periods=1).mean()
    data['ma30'] = data['close'].rolling(30, min_periods=1).mean()
    data['volatility'] = data['return_pct'].rolling(7, min_periods=1).std()
    
    # Advanced indicators
    delta = data['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(14, min_periods=1).mean()
    loss = -delta.where(delta < 0, 0).rolling(14, min_periods=1).mean()
    rs = gain / loss
    data['rsi'] = 100 - (100 / (1 + rs))

    ema12 = data['close'].ewm(span=12).mean()
    ema26 = data['close'].ewm(span=26).mean()
    data['macd'] = ema12 - ema26
    data['signal_line'] = data['macd'].ewm(span=9).mean()
    data['macd_histogram'] = data['macd'] - data['signal_line']

    data['bb_middle'] = data['close'].rolling(20, min_periods=1).mean()
    bb_std = data['close'].rolling(20, min_periods=1).std()
    data['bb_upper'] = data['bb_middle'] + (bb_std * 2)
    data['bb_lower'] = data['bb_middle'] - (bb_std * 2)
    
    data['momentum'] = ((data['close'] - data['close'].rolling(30, min_periods=1).mean()) / 
                       data['close'].rolling(30, min_periods=1).mean()) * 100
    
    window = min(252, len(data))
    data['high_52w'] = data['close'].rolling(window, min_periods=1).max()
    data['low_52w'] = data['close'].rolling(window, min_periods=1).min()
    
    data['vol_ma'] = data['volume'].rolling(20, min_periods=1).mean()
    data['vol_ratio'] = data['volume'] / data['vol_ma']
    
    cache[cache_key] = data.copy()
    cache_time[cache_key] = datetime.now()
    
    logger.info(f"Fetched {len(data)} rows for {symbol}")
    return data


@app.get("/")
async def root():
    """Home page"""
    html = Path(__file__).parent / "dashboard.html"
    if html.exists():
        return HTMLResponse(content=html.read_text(encoding='utf-8'))
    return HTMLResponse("<h1>Stock Dashboard</h1><p><a href='/docs'>API Docs</a></p>")


@app.get("/companies")
def get_companies():
    """List all stocks"""
    stocks_list = []
    for symbol, name in STOCKS.items():
        stocks_list.append({
            "symbol": symbol,
            "name": name,
            "ticker": symbol.replace('.NS', '')
        })
    return {"count": len(stocks_list), "stocks": stocks_list}


@app.get("/stock/{symbol}")
def get_stock(symbol: str, days: int = 30):
    """Get stock price data"""
    if not symbol.endswith('.NS'):
        symbol = f"{symbol}.NS"
    
    if symbol not in STOCKS:
        raise HTTPException(404, "Stock not found")
    
    df = fetch_data(symbol, max(days, 365))
    recent = df.tail(days)
    
    result = []
    for _, row in recent.iterrows():
        result.append({
            "date": row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date']),
            "open": safe_float(row['open']),
            "high": safe_float(row['high']),
            "low": safe_float(row['low']),
            "close": safe_float(row['close']),
            "volume": int(row['volume']) if not math.isnan(float(row['volume'])) else 0,
            "return": safe_float(row['return_pct']),
            "ma7": safe_float(row['ma7']),
            "ma30": safe_float(row['ma30']),
            "rsi": safe_float(row['rsi']),
            "macd": safe_float(row['macd']),
        })
    
    return {
        "symbol": symbol,
        "name": STOCKS[symbol],
        "days": days,
        "data": result
    }


@app.get("/summary/{symbol}")
def get_summary(symbol: str):
    """Stock summary stats"""
    if not symbol.endswith('.NS'):
        symbol = f"{symbol}.NS"
    
    if symbol not in STOCKS:
        raise HTTPException(404, "Stock not found")
    
    df = fetch_data(symbol, 365)
    
    latest = df.iloc[-1]
    first = df.iloc[0]
    
    total_return = ((latest['close'] - first['close']) / first['close']) * 100
    
    return {
        "symbol": symbol,
        "name": STOCKS[symbol],
        "current_price": safe_float(latest['close']),
        "open_price": safe_float(latest['open']),
        "high_today": safe_float(latest['high']),
        "low_today": safe_float(latest['low']),
        "volume": int(latest['volume']) if not math.isnan(float(latest['volume'])) else 0,
        "year_high": safe_float(df['close'].max()),
        "year_low": safe_float(df['close'].min()),
        "year_avg": safe_float(df['close'].mean()),
        "total_return": safe_float(total_return),
        "avg_return": safe_float(df['return_pct'].mean()),
        "volatility": safe_float(df['return_pct'].std()),
        "momentum": safe_float(latest['momentum']),
        "rsi": safe_float(latest['rsi']),
        "macd": safe_float(latest['macd']),
        "last_update": latest['date'].strftime('%Y-%m-%d %H:%M') if hasattr(latest['date'], 'strftime') else str(latest['date'])
    }


@app.get("/compare")
def compare_stocks(stock1: str, stock2: str, days: int = 90):
    """Compare two stocks"""
    if not stock1.endswith('.NS'):
        stock1 = f"{stock1}.NS"
    if not stock2.endswith('.NS'):
        stock2 = f"{stock2}.NS"
    
    if stock1 not in STOCKS or stock2 not in STOCKS:
        raise HTTPException(404, "One or both stocks not found")
    
    df1 = fetch_data(stock1, days)
    df2 = fetch_data(stock2, days)
    
    # Normalize prices
    df1_norm = ((df1['close'] - df1['close'].iloc[0]) / df1['close'].iloc[0]) * 100
    df2_norm = ((df2['close'] - df2['close'].iloc[0]) / df2['close'].iloc[0]) * 100
    
    # Calculate correlation
    corr = df1['close'].tail(days).corr(df2['close'].tail(days))
    
    dates = [d.strftime('%Y-%m-%d') if hasattr(d, 'strftime') else str(d) 
             for d in df1['date'].tail(days)]
    
    return {
        "stock1": {
            "symbol": stock1,
            "name": STOCKS[stock1],
            "start_price": safe_float(df1['close'].tail(days).iloc[0]),
            "end_price": safe_float(df1['close'].iloc[-1]),
            "return": safe_float(df1_norm.iloc[-1]),
            "volatility": safe_float(df1['return_pct'].tail(days).std()),
            "avg_volume": int(df1['volume'].tail(days).mean()) if not math.isnan(float(df1['volume'].tail(days).mean())) else 0
        },
        "stock2": {
            "symbol": stock2,
            "name": STOCKS[stock2],
            "start_price": safe_float(df2['close'].tail(days).iloc[0]),
            "end_price": safe_float(df2['close'].iloc[-1]),
            "return": safe_float(df2_norm.iloc[-1]),
            "volatility": safe_float(df2['return_pct'].tail(days).std()),
            "avg_volume": int(df2['volume'].tail(days).mean()) if not math.isnan(float(df2['volume'].tail(days).mean())) else 0
        },
        "analysis": {
            "correlation": safe_float(corr, 3),
            "better_performer": stock1 if (df1_norm.iloc[-1] or 0) > (df2_norm.iloc[-1] or 0) else stock2,
            "return_diff": safe_float(abs((df1_norm.iloc[-1] or 0) - (df2_norm.iloc[-1] or 0))),
            "days": days
        },
        "chart": {
            "dates": dates,
            "stock1_data": [safe_float(x) for x in df1_norm.tail(days).tolist()],
            "stock2_data": [safe_float(x) for x in df2_norm.tail(days).tolist()]
        }
    }


@app.get("/insights")
def market_insights(days: int = 30):
    """Get market insights"""
    results = []
    
    for symbol, name in STOCKS.items():
        try:
            df = fetch_data(symbol, days)
            period_data = df.tail(days)
            
            ret = ((period_data['close'].iloc[-1] - period_data['close'].iloc[0]) / 
                   period_data['close'].iloc[0]) * 100
            
            results.append({
                "symbol": symbol,
                "name": name,
                "ticker": symbol.replace('.NS', ''),
                "return": safe_float(ret),
                "price": safe_float(period_data['close'].iloc[-1]),
                "volatility": safe_float(period_data['return_pct'].std()),
                "momentum": safe_float(period_data['momentum'].iloc[-1]),
                "rsi": safe_float(period_data['rsi'].iloc[-1]),
                "volume": int(period_data['volume'].mean()) if not math.isnan(float(period_data['volume'].mean())) else 0
            })
        except:
            continue
    
    results.sort(key=lambda x: x['return'], reverse=True)
    
    return {
        "period": f"{days} days",
        "gainers": results[:3],
        "losers": results[-3:],
        "all": results
    }


@app.get("/technical/{symbol}")
def technical_analysis(symbol: str):
    """Technical indicators for a stock"""
    if not symbol.endswith('.NS'):
        symbol = f"{symbol}.NS"
    
    if symbol not in STOCKS:
        raise HTTPException(404, "Stock not found")
    
    df = fetch_data(symbol, 365)
    latest = df.iloc[-1]
    
    # Trading signals
    signals = []
    
    # RSI signal
    rsi = latest['rsi']
    if rsi < 30:
        signals.append({"indicator": "RSI", "signal": "Buy", "value": round(float(rsi), 2), "reason": "Oversold"})
    elif rsi > 70:
        signals.append({"indicator": "RSI", "signal": "Sell", "value": round(float(rsi), 2), "reason": "Overbought"})
    else:
        signals.append({"indicator": "RSI", "signal": "Hold", "value": round(float(rsi), 2), "reason": "Neutral"})
    
    # MACD signal
    if latest['macd'] > latest['signal_line']:
        macd_signal = "Buy" if latest['macd_histogram'] > 0 else "Hold"
    else:
        macd_signal = "Sell"
    signals.append({
        "indicator": "MACD",
        "signal": macd_signal,
        "macd": round(float(latest['macd']), 2),
        "signal_line": round(float(latest['signal_line']), 2)
    })
    
    # Moving Average signal
    if latest['close'] > latest['ma30']:
        ma_signal = "Buy"
    else:
        ma_signal = "Sell"
    signals.append({
        "indicator": "MA Crossover",
        "signal": ma_signal,
        "price": round(float(latest['close']), 2),
        "ma30": round(float(latest['ma30']), 2)
    })
    
    # Bollinger Bands signal
    if latest['close'] < latest['bb_lower']:
        bb_signal = "Buy"
        bb_reason = "Below lower band"
    elif latest['close'] > latest['bb_upper']:
        bb_signal = "Sell"
        bb_reason = "Above upper band"
    else:
        bb_signal = "Hold"
        bb_reason = "Within bands"
    signals.append({
        "indicator": "Bollinger Bands",
        "signal": bb_signal,
        "reason": bb_reason,
        "upper": round(float(latest['bb_upper']), 2),
        "lower": round(float(latest['bb_lower']), 2)
    })
    
    return {
        "symbol": symbol,
        "name": STOCKS[symbol],
        "signals": signals,
        "indicators": {
            "rsi": safe_float(latest['rsi']),
            "macd": safe_float(latest['macd']),
            "signal_line": safe_float(latest['signal_line']),
            "ma7": safe_float(latest['ma7']),
            "ma30": safe_float(latest['ma30']),
            "bb_upper": safe_float(latest['bb_upper']),
            "bb_middle": safe_float(latest['bb_middle']),
            "bb_lower": safe_float(latest['bb_lower']),
            "momentum": safe_float(latest['momentum']),
            "volatility": safe_float(df['return_pct'].tail(30).std())
        }
    }


@app.get("/export/{symbol}")
def export_data(symbol: str, days: int = 90, format: str = "json"):
    """Export stock data"""
    if not symbol.endswith('.NS'):
        symbol = f"{symbol}.NS"
    
    if symbol not in STOCKS:
        raise HTTPException(404, "Stock not found")
    
    df = fetch_data(symbol, days)
    
    if format == "csv":
        csv_data = df.to_csv(index=False)
        return {"format": "csv", "data": csv_data}
    else:
        return {"format": "json", "data": df.to_dict(orient='records')}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
