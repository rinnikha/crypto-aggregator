"""
Abstract base classes for exchange adapters.

These define the interface that all exchange implementations must follow.
This ensures consistent behavior across different exchanges and makes it
easy to add new exchanges without modifying existing code.
"""

from abc import ABC, abstractmethod
from typing import Optional, Type
from datetime import datetime

from app.models import (
    Ticker,
    OrderBook,
    TradingPair,
    P2POffer,
    TradeSide,
    PaymentMethod,
)


class ExchangeError(Exception):
    """Base exception for exchange-related errors"""
    pass


class RateLimitError(ExchangeError):
    """Raised when exchange rate limit is hit"""
    pass


class InvalidSymbolError(ExchangeError):
    """Raised when symbol is not valid for the exchange"""
    pass


class AuthenticationError(ExchangeError):
    """Raised when authentication fails"""
    pass


class SpotClientBase(ABC):
    """
    Abstract interface for spot market data.
    
    All spot exchange clients must implement these methods.
    The interface is designed to be async to support concurrent
    requests to multiple exchanges.
    
    Symbol Format:
        All methods use normalized symbol format: "BASE/QUOTE"
        Examples: "BTC/USDT", "ETH/BTC", "SOL/USDC"
        
        Each implementation must handle conversion to/from
        the exchange's native symbol format.
    """
    
    @property
    @abstractmethod
    def exchange_name(self) -> str:
        """
        Return the exchange identifier.
        
        This should be a lowercase string like 'binance', 'bybit', 'okx'.
        Used for identifying data sources in responses.
        """
        pass
    
    @property
    @abstractmethod
    def base_url(self) -> str:
        """Return the base API URL for this exchange"""
        pass
    
    @abstractmethod
    async def get_ticker(self, symbol: str) -> Ticker:
        """
        Get current ticker for a single trading pair.
        
        Args:
            symbol: Normalized symbol format "BASE/QUOTE" (e.g., "BTC/USDT")
            
        Returns:
            Ticker object with current price data
            
        Raises:
            InvalidSymbolError: If symbol is not valid for this exchange
            ExchangeError: For other API errors
        """
        pass
    
    @abstractmethod
    async def get_all_tickers(self) -> list[Ticker]:
        """
        Get tickers for all available trading pairs.
        
        This is typically more efficient than calling get_ticker
        multiple times, as most exchanges provide a bulk endpoint.
        
        Returns:
            List of Ticker objects for all pairs
        """
        pass
    
    @abstractmethod
    async def get_orderbook(self, symbol: str, limit: int = 20) -> OrderBook:
        """
        Get order book for a trading pair.
        
        Args:
            symbol: Normalized symbol format "BASE/QUOTE"
            limit: Number of price levels to fetch (default: 20)
            
        Returns:
            OrderBook with bids and asks
        """
        pass
    
    @abstractmethod
    async def get_trading_pairs(self) -> list[TradingPair]:
        """
        Get metadata for all available trading pairs.
        
        Returns:
            List of TradingPair objects with pair specifications
        """
        pass
    
    # Symbol conversion methods
    
    @abstractmethod
    def normalize_symbol(self, exchange_symbol: str) -> str:
        """
        Convert exchange-specific symbol to normalized format.
        
        Example for Binance: "BTCUSDT" -> "BTC/USDT"
        """
        pass
    
    @abstractmethod
    def denormalize_symbol(self, symbol: str) -> str:
        """
        Convert normalized symbol to exchange-specific format.
        
        Example for Binance: "BTC/USDT" -> "BTCUSDT"
        """
        pass
    
    def parse_symbol(self, symbol: str) -> tuple[str, str]:
        """
        Parse normalized symbol into base and quote currencies.
        
        Args:
            symbol: Normalized symbol "BASE/QUOTE"
            
        Returns:
            Tuple of (base, quote)
        """
        if "/" not in symbol:
            raise ValueError(f"Invalid symbol format: {symbol}. Expected 'BASE/QUOTE'")
        parts = symbol.split("/")
        if len(parts) != 2:
            raise ValueError(f"Invalid symbol format: {symbol}. Expected 'BASE/QUOTE'")
        return parts[0].upper(), parts[1].upper()


class P2PClientBase(ABC):
    """
    Abstract interface for P2P marketplace data.
    
    P2P markets allow users to trade directly with each other,
    typically for fiat currency. This interface provides access
    to offer listings and market data.
    """
    
    @property
    @abstractmethod
    def exchange_name(self) -> str:
        """Return the exchange identifier"""
        pass
    
    @property
    @abstractmethod
    def base_url(self) -> str:
        """Return the base API URL for P2P endpoints"""
        pass
    
    @abstractmethod
    async def get_offers(
        self,
        asset: str,
        fiat: str,
        side: TradeSide,
        payment_method: Optional[PaymentMethod] = None,
        limit: int = 20,
    ) -> list[P2POffer]:
        """
        Get P2P offers matching criteria.
        
        Args:
            asset: Cryptocurrency to trade ("USDT", "BTC")
            fiat: Fiat currency ("USD", "EUR", "RUB")
            side: BUY (you buy crypto) or SELL (you sell crypto)
            payment_method: Filter by payment method (optional)
            limit: Maximum number of offers to return
            
        Returns:
            List of P2POffer objects sorted by price (best first)
        """
        pass
    
    @abstractmethod
    async def get_supported_assets(self) -> list[str]:
        """
        Get list of assets available for P2P trading.
        
        Returns:
            List of asset symbols like ["USDT", "BTC", "ETH"]
        """
        pass
    
    @abstractmethod
    async def get_supported_fiats(self) -> list[str]:
        """
        Get list of fiat currencies supported.
        
        Returns:
            List of fiat codes like ["USD", "EUR", "GBP"]
        """
        pass
    
    @abstractmethod
    async def get_payment_methods(self, fiat: str) -> list[PaymentMethod]:
        """
        Get available payment methods for a fiat currency.
        
        Args:
            fiat: Fiat currency code
            
        Returns:
            List of available PaymentMethod values
        """
        pass


class ExchangeAdapter:
    """
    Container for exchange-specific clients.
    
    Not all exchanges support all features (e.g., not all have P2P).
    This class groups the available clients for an exchange.
    
    Usage:
        adapter = ExchangeAdapter(
            spot=BinanceSpotClient(),
            p2p=BinanceP2PClient()
        )
        
        if adapter.has_spot:
            ticker = await adapter.spot.get_ticker("BTC/USDT")
    """
    
    def __init__(
        self,
        spot: Optional[SpotClientBase] = None,
        p2p: Optional[P2PClientBase] = None,
    ):
        self.spot = spot
        self.p2p = p2p
    
    @property
    def exchange_name(self) -> Optional[str]:
        """Get exchange name from available clients"""
        if self.spot:
            return self.spot.exchange_name
        if self.p2p:
            return self.p2p.exchange_name
        return None
    
    @property
    def has_spot(self) -> bool:
        """Check if spot market data is available"""
        return self.spot is not None
    
    @property
    def has_p2p(self) -> bool:
        """Check if P2P market data is available"""
        return self.p2p is not None
    
    def __repr__(self) -> str:
        features = []
        if self.has_spot:
            features.append("spot")
        if self.has_p2p:
            features.append("p2p")
        return f"ExchangeAdapter({self.exchange_name}, features={features})"
