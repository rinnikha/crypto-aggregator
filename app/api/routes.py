"""
API Routes for market data endpoints.

This module defines the Flask endpoints for accessing
market data from various exchanges.
"""

import asyncio
from functools import wraps
from flask import Blueprint, jsonify, request, current_app

from app.exchanges import BinanceSpotClient, ExchangeError, InvalidSymbolError


# Create blueprint
api = Blueprint("api", __name__)

# Global client instance (initialized on first request)
_binance_client = None


def get_binance_client() -> BinanceSpotClient:
    """Get or create Binance client singleton"""
    global _binance_client
    if _binance_client is None:
        _binance_client = BinanceSpotClient()
    return _binance_client


def async_route(f):
    """
    Decorator to run async functions in Flask routes.
    
    Flask is synchronous by default, so we need to run
    async code in an event loop.
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(f(*args, **kwargs))
        finally:
            loop.close()
    return wrapper


def handle_exchange_error(f):
    """Decorator to handle exchange errors uniformly"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except InvalidSymbolError as e:
            return jsonify({"error": str(e), "type": "invalid_symbol"}), 400
        except ExchangeError as e:
            return jsonify({"error": str(e), "type": "exchange_error"}), 502
        except Exception as e:
            current_app.logger.error(f"Unexpected error: {e}")
            return jsonify({"error": "Internal server error", "type": "internal_error"}), 500
    return wrapper


# =============================================================================
# Health & Info Endpoints
# =============================================================================

@api.route("/health")
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "crypto-aggregator",
        "version": "0.1.0",
    })


@api.route("/exchanges")
def list_exchanges():
    """List available exchanges and their capabilities"""
    return jsonify({
        "exchanges": [
            {
                "name": "binance",
                "display_name": "Binance",
                "features": ["spot"],  # Will add "p2p" in Phase 2
                "status": "active",
            }
        ]
    })


# =============================================================================
# Spot Market Endpoints
# =============================================================================

@api.route("/spot/ticker/<path:symbol>")
@handle_exchange_error
@async_route
async def get_ticker(symbol: str):
    """
    Get ticker for a single trading pair.
    
    URL: /api/spot/ticker/BTC/USDT
    
    Query params:
        exchange: Exchange to fetch from (default: binance)
    """
    # URL path uses / so symbol comes as "BTC/USDT"
    symbol = symbol.upper()
    
    exchange = request.args.get("exchange", "binance")
    
    if exchange != "binance":
        return jsonify({"error": f"Exchange '{exchange}' not supported yet"}), 400
    
    client = get_binance_client()
    ticker = await client.get_ticker(symbol)
    
    return jsonify({
        "success": True,
        "data": ticker.to_dict(),
    })


@api.route("/spot/tickers")
@handle_exchange_error
@async_route
async def get_all_tickers():
    """
    Get tickers for all trading pairs.
    
    Query params:
        exchange: Exchange to fetch from (default: binance)
        quote: Filter by quote currency (e.g., "USDT")
        limit: Max number of results (default: 100)
    """
    exchange = request.args.get("exchange", "binance")
    quote_filter = request.args.get("quote", "").upper()
    limit = int(request.args.get("limit", 100))
    
    if exchange != "binance":
        return jsonify({"error": f"Exchange '{exchange}' not supported yet"}), 400
    
    client = get_binance_client()
    tickers = await client.get_all_tickers()
    
    # Apply filters
    if quote_filter:
        tickers = [t for t in tickers if t.quote == quote_filter]
    
    # Sort by volume (descending) and limit
    tickers.sort(key=lambda t: t.quote_volume_24h or 0, reverse=True)
    tickers = tickers[:limit]
    
    return jsonify({
        "success": True,
        "count": len(tickers),
        "data": [t.to_dict() for t in tickers],
    })


@api.route("/spot/orderbook/<path:symbol>")
@handle_exchange_error
@async_route
async def get_orderbook(symbol: str):
    """
    Get order book for a trading pair.
    
    URL: /api/spot/orderbook/BTC/USDT
    
    Query params:
        exchange: Exchange to fetch from (default: binance)
        limit: Number of price levels (default: 20, max: 100)
    """
    symbol = symbol.upper()
    exchange = request.args.get("exchange", "binance")
    limit = min(int(request.args.get("limit", 20)), 100)
    
    if exchange != "binance":
        return jsonify({"error": f"Exchange '{exchange}' not supported yet"}), 400
    
    client = get_binance_client()
    orderbook = await client.get_orderbook(symbol, limit=limit)
    
    return jsonify({
        "success": True,
        "data": orderbook.to_dict(),
    })


@api.route("/spot/pairs")
@handle_exchange_error
@async_route
async def get_trading_pairs():
    """
    Get all available trading pairs.
    
    Query params:
        exchange: Exchange to fetch from (default: binance)
        quote: Filter by quote currency (e.g., "USDT")
        active: Filter by active status (default: true)
    """
    exchange = request.args.get("exchange", "binance")
    quote_filter = request.args.get("quote", "").upper()
    active_only = request.args.get("active", "true").lower() == "true"
    
    if exchange != "binance":
        return jsonify({"error": f"Exchange '{exchange}' not supported yet"}), 400
    
    client = get_binance_client()
    pairs = await client.get_trading_pairs()
    
    # Apply filters
    if active_only:
        pairs = [p for p in pairs if p.is_active]
    
    if quote_filter:
        pairs = [p for p in pairs if p.quote == quote_filter]
    
    return jsonify({
        "success": True,
        "count": len(pairs),
        "data": [p.to_dict() for p in pairs],
    })
