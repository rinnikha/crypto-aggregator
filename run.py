#!/usr/bin/env python3
"""
Entry point for the Crypto Aggregator API.

Run with: python run.py
"""

from app import create_app
from config import config


app = create_app()


if __name__ == "__main__":
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           Crypto Market Data Aggregator v0.1.0               ║
╠══════════════════════════════════════════════════════════════╣
║  Server: http://{config.HOST}:{config.PORT}                            ║
║  API:    http://{config.HOST}:{config.PORT}{config.API_PREFIX}                        ║
╠══════════════════════════════════════════════════════════════╣
║  Endpoints:                                                  ║
║    GET /api/health              - Health check               ║
║    GET /api/exchanges           - List exchanges             ║
║    GET /api/spot/ticker/BTC/USDT - Get ticker               ║
║    GET /api/spot/tickers        - Get all tickers            ║
║    GET /api/spot/orderbook/BTC/USDT - Get order book        ║
║    GET /api/spot/pairs          - Get trading pairs          ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
    )
