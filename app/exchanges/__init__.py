"""Exchange adapters."""

from .base import (
    SpotClientBase,
    P2PClientBase,
    ExchangeAdapter,
    ExchangeError,
    RateLimitError,
    InvalidSymbolError,
    AuthenticationError,
)
from .binance import BinanceSpotClient

__all__ = [
    # Base classes
    "SpotClientBase",
    "P2PClientBase",
    "ExchangeAdapter",
    # Exceptions
    "ExchangeError",
    "RateLimitError",
    "InvalidSymbolError",
    "AuthenticationError",
    # Implementations
    "BinanceSpotClient",
]
