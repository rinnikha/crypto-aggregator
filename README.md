# Crypto Market Data Aggregator

A multi-exchange cryptocurrency market data aggregator for spot prices, volumes, and P2P offers.

## Project Structure

```
crypto-aggregator/
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py            # API endpoints
│   ├── exchanges/
│   │   ├── __init__.py
│   │   ├── base.py              # Abstract base classes
│   │   └── binance/
│   │       ├── __init__.py
│   │       ├── spot.py          # Binance spot client
│   │       └── p2p.py           # Binance P2P client (Phase 2)
│   ├── models/
│   │   ├── __init__.py
│   │   └── market.py            # Data models (Ticker, OrderBook, etc.)
│   └── services/
│       ├── __init__.py
│       └── manager.py           # Exchange manager (Phase 3)
├── config/
│   ├── __init__.py
│   └── settings.py              # Configuration
├── tests/
│   └── __init__.py
├── requirements.txt
├── run.py                       # Entry point
└── README.md
```

## Phase 1 Goals

- [x] Project structure
- [x] Core data models (Ticker, OrderBook, TradingPair)
- [x] Abstract exchange interface
- [x] Binance spot client implementation
- [x] Flask API with basic endpoints
- [ ] Test with real API calls

## Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Run the server
python run.py
```

## API Endpoints (Phase 1)

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check |
| `GET /api/exchanges` | List available exchanges |
| `GET /api/spot/ticker/<symbol>` | Get ticker for symbol (e.g., BTC/USDT) |
| `GET /api/spot/tickers` | Get all tickers |
| `GET /api/spot/orderbook/<symbol>` | Get order book |
| `GET /api/spot/pairs` | Get available trading pairs |

## Example Usage

```bash
# Get BTC/USDT ticker from Binance
curl http://localhost:5000/api/spot/ticker/BTC/USDT

# Get all tickers
curl http://localhost:5000/api/spot/tickers

# Get order book
curl http://localhost:5000/api/spot/orderbook/BTC/USDT?limit=10
```
