"""
Flask application factory.

Creates and configures the Flask application.
"""

from flask import Flask

from config import config
from app.api import api


def create_app() -> Flask:
    """
    Create and configure Flask application.
    
    Returns:
        Configured Flask app instance
    """
    app = Flask(__name__)
    
    # Load configuration
    app.config["DEBUG"] = config.DEBUG
    
    # Register blueprints
    app.register_blueprint(api, url_prefix=config.API_PREFIX)
    
    # Root endpoint
    @app.route("/")
    def index():
        return {
            "name": "Crypto Market Data Aggregator",
            "version": "0.1.0",
            "docs": f"{config.API_PREFIX}/health",
            "endpoints": {
                "health": f"{config.API_PREFIX}/health",
                "exchanges": f"{config.API_PREFIX}/exchanges",
                "ticker": f"{config.API_PREFIX}/spot/ticker/<symbol>",
                "tickers": f"{config.API_PREFIX}/spot/tickers",
                "orderbook": f"{config.API_PREFIX}/spot/orderbook/<symbol>",
                "pairs": f"{config.API_PREFIX}/spot/pairs",
            }
        }
    
    return app
