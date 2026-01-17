"""
Binance Spot Market Client.

Implements the SpotClientBase interface for Binance exchange.
Uses Binance's public API endpoints (no authentication required for market data).

API Documentation: https://binance-docs.github.io/apidocs/spot/en/
"""

import aiohttp
import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Optional, Any

from app.exchanges.base import (
    SpotClientBase,
    ExchangeError,
    RateLimitError,
    InvalidSymbolError,
)
from app.models import Ticker, OrderBook, OrderBookLevel, TradingPair


class BinanceSpotClient(SpotClientBase):
    """
    Binance Spot Market Data Client.
    
    Fetches real-time market data from Binance's public API.
    No API key required for read-only market data.
    
    Rate Limits:
        - 1200 requests per minute for most endpoints
        - Weight-based system (some endpoints cost more)
        
    Symbol Format:
        - Binance uses: "BTCUSDT", "ETHBTC"
        - We normalize to: "BTC/USDT", "ETH/BTC"
    """
    
    BASE_URL = "https://api.binance.com"
    
    def __init__(self, session: Optional[aiohttp.ClientSession] = None):
        """
        Initialize Binance client.
        
        Args:
            session: Optional aiohttp session for connection pooling.
                     If not provided, a new session is created per request.
        """
        self._session = session
        self._symbols_cache: Optional[dict[str, dict]] = None
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl = 300  # 5 minutes
    
    @property
    def exchange_name(self) -> str:
        return "binance"
    
    @property
    def base_url(self) -> str:
        return self.BASE_URL
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
    ) -> Any:
        """
        Make HTTP request to Binance API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (e.g., "/api/v3/ticker/24hr")
            params: Query parameters
            
        Returns:
            Parsed JSON response
            
        Raises:
            RateLimitError: If rate limit is hit
            ExchangeError: For other API errors
        """
        session = await self._get_session()
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            async with session.request(method, url, params=params) as response:
                data = await response.json()
                
                if response.status == 429:
                    raise RateLimitError("Binance rate limit exceeded")
                
                if response.status == 418:
                    raise RateLimitError("Binance IP banned for rate limit violation")
                
                if response.status != 200:
                    error_msg = data.get("msg", "Unknown error")
                    error_code = data.get("code", response.status)
                    
                    if error_code == -1121:  # Invalid symbol
                        raise InvalidSymbolError(f"Invalid symbol: {error_msg}")
                    
                    raise ExchangeError(f"Binance API error {error_code}: {error_msg}")
                
                return data
                
        except aiohttp.ClientError as e:
            raise ExchangeError(f"Network error: {str(e)}")
    
    def normalize_symbol(self, exchange_symbol: str) -> str:
        """
        Convert Binance symbol to normalized format.
        
        Binance uses concatenated symbols like "BTCUSDT".
        We need exchange info to know where to split.
        
        For common pairs, we use heuristics:
        - Known quote currencies: USDT, USDC, BUSD, BTC, ETH, BNB
        """
        exchange_symbol = exchange_symbol.upper()
        
        # Common quote currencies in order of priority (longer first)
        quote_currencies = ["USDT", "USDC", "BUSD", "TUSD", "FDUSD", "BTC", "ETH", "BNB"]
        
        for quote in quote_currencies:
            if exchange_symbol.endswith(quote):
                base = exchange_symbol[:-len(quote)]
                if base:  # Make sure base is not empty
                    return f"{base}/{quote}"
        
        # Fallback: assume last 3-4 chars are quote
        # This is imperfect but handles most cases
        if len(exchange_symbol) > 4:
            return f"{exchange_symbol[:-4]}/{exchange_symbol[-4:]}"
        
        return exchange_symbol
    
    def denormalize_symbol(self, symbol: str) -> str:
        """
        Convert normalized symbol to Binance format.
        
        "BTC/USDT" -> "BTCUSDT"
        """
        base, quote = self.parse_symbol(symbol)
        return f"{base}{quote}"
    
    async def get_ticker(self, symbol: str) -> Ticker:
        """
        Get 24hr ticker for a single symbol.
        
        Uses: GET /api/v3/ticker/24hr
        Weight: 1
        """
        binance_symbol = self.denormalize_symbol(symbol)
        
        data = await self._request(
            "GET",
            "/api/v3/ticker/24hr",
            params={"symbol": binance_symbol}
        )
        
        return self._parse_ticker(data)
    
    async def get_all_tickers(self) -> list[Ticker]:
        """
        Get 24hr tickers for all symbols.
        
        Uses: GET /api/v3/ticker/24hr (without symbol param)
        Weight: 40
        
        Note: This returns a lot of data. Consider caching.
        """
        data = await self._request("GET", "/api/v3/ticker/24hr")
        
        tickers = []
        for item in data:
            try:
                ticker = self._parse_ticker(item)
                tickers.append(ticker)
            except (KeyError, ValueError) as e:
                # Skip malformed entries
                continue
        
        return tickers
    
    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        """
        Get order book for a symbol.
        
        Uses: GET /api/v3/depth
        Weight: Depends on limit (5-50: 2, 100: 5, 500: 10, 1000: 20, 5000: 50)
        
        Args:
            symbol: Normalized symbol "BASE/QUOTE"
            limit: Number of levels (valid: 5, 10, 20, 50, 100, 500, 1000, 5000)
        """
        binance_symbol = self.denormalize_symbol(symbol)
        
        # Binance only accepts specific limit values
        valid_limits = [5, 10, 20, 50, 100, 500, 1000, 5000]
        actual_limit = min(valid_limits, key=lambda x: abs(x - limit))
        
        data = await self._request(
            "GET",
            "/api/v3/depth",
            params={"symbol": binance_symbol, "limit": actual_limit}
        )
        
        base, quote = self.parse_symbol(symbol)
        
        bids = [
            OrderBookLevel(
                price=Decimal(str(level[0])),
                quantity=Decimal(str(level[1]))
            )
            for level in data["bids"]
        ]
        
        asks = [
            OrderBookLevel(
                price=Decimal(str(level[0])),
                quantity=Decimal(str(level[1]))
            )
            for level in data["asks"]
        ]
        
        return OrderBook(
            exchange=self.exchange_name,
            symbol=symbol,
            bids=bids,
            asks=asks,
            timestamp=datetime.utcnow(),
        )
    
    async def get_trading_pairs(self) -> list[TradingPair]:
        """
        Get all trading pairs with their specifications.
        
        Uses: GET /api/v3/exchangeInfo
        Weight: 10
        """
        data = await self._request("GET", "/api/v3/exchangeInfo")
        
        pairs = []
        for symbol_info in data["symbols"]:
            try:
                pair = self._parse_trading_pair(symbol_info)
                pairs.append(pair)
            except (KeyError, ValueError):
                continue
        
        return pairs
    
    def _parse_ticker(self, data: dict) -> Ticker:
        """Parse Binance ticker response into Ticker model"""
        symbol = self.normalize_symbol(data["symbol"])
        base, quote = self.parse_symbol(symbol)
        
        return Ticker(
            exchange=self.exchange_name,
            symbol=symbol,
            base=base,
            quote=quote,
            last_price=Decimal(str(data["lastPrice"])),
            bid=Decimal(str(data["bidPrice"])) if data.get("bidPrice") else None,
            ask=Decimal(str(data["askPrice"])) if data.get("askPrice") else None,
            high_24h=Decimal(str(data["highPrice"])) if data.get("highPrice") else None,
            low_24h=Decimal(str(data["lowPrice"])) if data.get("lowPrice") else None,
            volume_24h=Decimal(str(data["volume"])) if data.get("volume") else None,
            quote_volume_24h=Decimal(str(data["quoteVolume"])) if data.get("quoteVolume") else None,
            change_24h_percent=Decimal(str(data["priceChangePercent"])) if data.get("priceChangePercent") else None,
            timestamp=datetime.utcnow(),
            raw=data,
        )
    
    def _parse_trading_pair(self, data: dict) -> TradingPair:
        """Parse Binance symbol info into TradingPair model"""
        base = data["baseAsset"]
        quote = data["quoteAsset"]
        symbol = f"{base}/{quote}"
        
        # Extract filter values
        min_qty = None
        max_qty = None
        min_notional = None
        price_precision = data.get("quotePrecision")
        qty_precision = data.get("baseAssetPrecision")
        
        for filter_info in data.get("filters", []):
            filter_type = filter_info["filterType"]
            
            if filter_type == "LOT_SIZE":
                min_qty = Decimal(str(filter_info.get("minQty", 0)))
                max_qty = Decimal(str(filter_info.get("maxQty", 0)))
            elif filter_type == "NOTIONAL" or filter_type == "MIN_NOTIONAL":
                min_notional = Decimal(str(filter_info.get("minNotional", 0)))
        
        return TradingPair(
            exchange=self.exchange_name,
            symbol=symbol,
            base=base,
            quote=quote,
            is_active=data["status"] == "TRADING",
            min_quantity=min_qty,
            max_quantity=max_qty,
            min_notional=min_notional,
            price_precision=price_precision,
            quantity_precision=qty_precision,
        )
    
    async def close(self):
        """Close the aiohttp session"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
