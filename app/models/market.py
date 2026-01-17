"""
Core data models for market data.

These models define the normalized structure that all exchange adapters
must return, regardless of how each exchange's API formats data.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Any


class TradeSide(Enum):
    """Side of a trade or P2P offer"""
    BUY = "buy"
    SELL = "sell"


class PaymentMethod(Enum):
    """Common P2P payment methods"""
    BANK_TRANSFER = "bank_transfer"
    CARD = "card"
    CASH = "cash"
    WISE = "wise"
    REVOLUT = "revolut"
    PAYPAL = "paypal"
    SEPA = "sepa"
    OTHER = "other"


@dataclass
class Ticker:
    """
    Current price snapshot for a trading pair.
    
    This is the primary model for spot market price data.
    All exchanges must normalize their ticker data to this format.
    """
    exchange: str               # Exchange identifier, e.g., "binance"
    symbol: str                 # Normalized format: "BTC/USDT"
    base: str                   # Base currency: "BTC"
    quote: str                  # Quote currency: "USDT"
    last_price: Decimal         # Last traded price
    bid: Optional[Decimal]      # Best bid price
    ask: Optional[Decimal]      # Best ask price
    high_24h: Optional[Decimal] # 24h high
    low_24h: Optional[Decimal]  # 24h low
    volume_24h: Optional[Decimal]       # 24h volume in base currency
    quote_volume_24h: Optional[Decimal] # 24h volume in quote currency
    change_24h_percent: Optional[Decimal]  # 24h price change percentage
    timestamp: datetime         # When this data was fetched
    raw: dict = field(default_factory=dict)  # Original API response
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dictionary"""
        return {
            "exchange": self.exchange,
            "symbol": self.symbol,
            "base": self.base,
            "quote": self.quote,
            "last_price": str(self.last_price),
            "bid": str(self.bid) if self.bid else None,
            "ask": str(self.ask) if self.ask else None,
            "high_24h": str(self.high_24h) if self.high_24h else None,
            "low_24h": str(self.low_24h) if self.low_24h else None,
            "volume_24h": str(self.volume_24h) if self.volume_24h else None,
            "quote_volume_24h": str(self.quote_volume_24h) if self.quote_volume_24h else None,
            "change_24h_percent": str(self.change_24h_percent) if self.change_24h_percent else None,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class OrderBookLevel:
    """Single price level in an order book"""
    price: Decimal
    quantity: Decimal
    
    def to_dict(self) -> dict:
        return {
            "price": str(self.price),
            "quantity": str(self.quantity),
        }


@dataclass
class OrderBook:
    """
    Order book snapshot for a trading pair.
    
    Bids are sorted from highest (best) to lowest price.
    Asks are sorted from lowest (best) to highest price.
    """
    exchange: str
    symbol: str
    bids: list[OrderBookLevel]  # Buy orders, best first
    asks: list[OrderBookLevel]  # Sell orders, best first
    timestamp: datetime
    
    @property
    def spread(self) -> Optional[Decimal]:
        """Absolute spread between best bid and ask"""
        if self.bids and self.asks:
            return self.asks[0].price - self.bids[0].price
        return None
    
    @property
    def spread_percent(self) -> Optional[Decimal]:
        """Spread as percentage of mid price"""
        if self.bids and self.asks:
            mid = (self.bids[0].price + self.asks[0].price) / 2
            if mid > 0:
                return (self.spread / mid) * 100
        return None
    
    @property
    def mid_price(self) -> Optional[Decimal]:
        """Mid price between best bid and ask"""
        if self.bids and self.asks:
            return (self.bids[0].price + self.asks[0].price) / 2
        return None
    
    def to_dict(self) -> dict:
        return {
            "exchange": self.exchange,
            "symbol": self.symbol,
            "bids": [level.to_dict() for level in self.bids],
            "asks": [level.to_dict() for level in self.asks],
            "spread": str(self.spread) if self.spread else None,
            "spread_percent": str(self.spread_percent) if self.spread_percent else None,
            "mid_price": str(self.mid_price) if self.mid_price else None,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TradingPair:
    """
    Trading pair metadata.
    
    Contains information about a trading pair's specifications,
    such as minimum order size and price precision.
    """
    exchange: str
    symbol: str                 # Normalized: "BTC/USDT"
    base: str                   # "BTC"
    quote: str                  # "USDT"
    is_active: bool             # Whether trading is enabled
    min_quantity: Optional[Decimal] = None
    max_quantity: Optional[Decimal] = None
    min_notional: Optional[Decimal] = None  # Minimum order value
    price_precision: Optional[int] = None   # Decimal places for price
    quantity_precision: Optional[int] = None  # Decimal places for quantity
    
    def to_dict(self) -> dict:
        return {
            "exchange": self.exchange,
            "symbol": self.symbol,
            "base": self.base,
            "quote": self.quote,
            "is_active": self.is_active,
            "min_quantity": str(self.min_quantity) if self.min_quantity else None,
            "max_quantity": str(self.max_quantity) if self.max_quantity else None,
            "min_notional": str(self.min_notional) if self.min_notional else None,
            "price_precision": self.price_precision,
            "quantity_precision": self.quantity_precision,
        }


@dataclass
class P2POffer:
    """
    Single P2P offer from a merchant.
    
    Represents a buy or sell offer on a P2P marketplace
    with associated payment methods and merchant info.
    """
    exchange: str
    asset: str                              # "USDT", "BTC"
    fiat: str                               # "USD", "EUR", "RUB"
    side: TradeSide                         # BUY or SELL
    price: Decimal                          # Price in fiat per 1 unit of asset
    min_amount: Decimal                     # Min trade size in fiat
    max_amount: Decimal                     # Max trade size in fiat
    available_quantity: Decimal             # Asset amount available
    payment_methods: list[PaymentMethod]
    merchant_name: str
    merchant_trades_count: Optional[int] = None
    merchant_completion_rate: Optional[Decimal] = None  # e.g., 98.5%
    timestamp: datetime = field(default_factory=datetime.utcnow)
    raw: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "exchange": self.exchange,
            "asset": self.asset,
            "fiat": self.fiat,
            "side": self.side.value,
            "price": str(self.price),
            "min_amount": str(self.min_amount),
            "max_amount": str(self.max_amount),
            "available_quantity": str(self.available_quantity),
            "payment_methods": [pm.value for pm in self.payment_methods],
            "merchant_name": self.merchant_name,
            "merchant_trades_count": self.merchant_trades_count,
            "merchant_completion_rate": str(self.merchant_completion_rate) if self.merchant_completion_rate else None,
            "timestamp": self.timestamp.isoformat(),
        }
