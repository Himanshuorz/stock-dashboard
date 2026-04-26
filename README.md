# 📈 NSE Stock Dashboard

A real-time Indian stock market analysis dashboard powered by **FastAPI** and **yfinance**, featuring interactive charts, technical analysis, and market insights.

---

## 🚀 Features

| Feature | Description |
|---|---|
| **Live Price Charts** | Interactive candlestick/line charts with MA7 & MA30 overlays |
| **⚖️ Compare Stocks** | Side-by-side normalized performance comparison of any two NSE stocks |
| **🔍 Market Insights** | Top Gainers & Top Losers across the entire tracked universe |
| **📐 Technical Analysis** | RSI, MACD, Bollinger Bands, and Moving Average signals with Buy/Hold/Sell indicators |
| **📊 Summary Stats** | Current price, 52-week high/low, volatility, momentum, and more |

---

## 🛠️ Tech Stack

- **Backend**: Python · FastAPI · Uvicorn
- **Data**: yfinance (Yahoo Finance) · pandas · numpy
- **Frontend**: Vanilla HTML/CSS/JS · Chart.js
- **Deployment**: Docker · Docker Compose (optional)

---

## 📦 Installation & Setup

### Prerequisites

- Python 3.10+
- pip

### 1. Clone the repository

```bash
git clone https://github.com/your-username/stock-dashboard.git
cd stock-dashboard
```

### 2. Install dependencies

```bash
pip install fastapi uvicorn yfinance pandas numpy
```

### 3. Run the server

```bash
python app.py
```

The dashboard will be available at **http://localhost:8000**

## 🐳 Docker Setup (Optional)

```bash
docker-compose up --build
```

## ☁️ Deployment to Render

### Quick Deploy (Windows)
Run the deployment script:
```bash
deploy.bat
```

### Quick Deploy (Linux/Mac)
```bash
chmod +x deploy.sh
./deploy.sh
```

### Manual Deploy
1. Install GitHub CLI: `winget install --id GitHub.cli`
2. Authenticate: `gh auth login`
3. Create repo: `gh repo create stock-dashboard --public --source=. --push`
4. Go to [render.com](https://render.com)
5. Create Web Service with these settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT`

Your app will be live at: `https://stock-dashboard.onrender.com`

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Dashboard UI |
| `GET` | `/companies` | List all tracked stocks |
| `GET` | `/stock/{symbol}?days=90` | Historical price data with indicators |
| `GET` | `/summary/{symbol}` | Current stats & metrics |
| `GET` | `/compare?stock1=X&stock2=Y&days=90` | Compare two stocks (normalized %) |
| `GET` | `/insights?days=30` | Market-wide top gainers & losers |
| `GET` | `/technical/{symbol}` | RSI, MACD, Bollinger Bands signals |
| `GET` | `/export/{symbol}?format=csv` | Export stock data as CSV or JSON |

**Interactive API docs**: http://localhost:8000/docs

---

## 📊 Tracked Stocks (NSE)

| Ticker | Company |
|---|---|
| RELIANCE | Reliance Industries |
| TCS | Tata Consultancy Services |
| INFY | Infosys |
| HDFCBANK | HDFC Bank |
| ICICIBANK | ICICI Bank |
| HINDUNILVR | Hindustan Unilever |
| ITC | ITC Limited |
| SBIN | State Bank of India |
| BHARTIARTL | Bharti Airtel |
| WIPRO | Wipro |
| LT | Larsen & Toubro |
| MARUTI | Maruti Suzuki |

---

## 📐 Technical Indicators

- **RSI (14)** — Relative Strength Index; below 30 = Buy, above 70 = Sell
- **MACD** — 12/26 EMA crossover with 9-period signal line
- **Bollinger Bands (20, 2σ)** — Price channel for volatility detection
- **MA7 / MA30** — Short and medium-term moving averages
- **Momentum** — Price vs. 30-day rolling average
- **Volatility** — Rolling standard deviation of daily returns

---

## 🗂️ Project Structure

```
stock-dashboard/
├── app.py              # FastAPI backend — all routes & data logic
├── dashboard.html      # Frontend UI (single-page app)
├── docker-compose.yml  # Docker configuration
└── README.md           # This file
```

---

## ⚙️ Configuration

Data is cached in-memory for **1 hour** per symbol to reduce API calls to Yahoo Finance. To change the cache duration, edit `app.py`:

```python
if age < 1:  # hours
```

---

