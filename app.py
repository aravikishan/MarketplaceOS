"""MarketplaceOS -- E-commerce marketplace backend.

Flask entry point that wires up blueprints, initializes the database,
and seeds sample marketplace data on first run.
"""

import json
import os
import sys

from flask import Flask

import config
from models.database import init_db
from routes.api import api_bp
from routes.views import views_bp


def create_app(testing=False):
    """Application factory for MarketplaceOS.

    Args:
        testing: If True, use in-memory SQLite and enable test mode.

    Returns:
        Configured Flask application.
    """
    app = Flask(__name__)

    # Configuration
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "marketplaceos-dev-key-change-me")
    if testing:
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        app.config["TESTING"] = True
    else:
        app.config["SQLALCHEMY_DATABASE_URI"] = config.SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Initialize database
    init_db(app)

    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(views_bp)

    # Seed data on first run (skip in testing mode)
    if not testing:
        with app.app_context():
            _seed_demo_data()

    return app


def _seed_demo_data():
    """Load seed data if the database is empty."""
    from models.schemas import Seller
    if Seller.query.count() > 0:
        return

    seed_path = os.path.join(os.path.dirname(__file__), "seed_data", "data.json")
    if not os.path.exists(seed_path):
        return

    with open(seed_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    from services.catalog import CatalogService
    from services.order_engine import OrderEngine

    CatalogService.seed_categories(data.get("categories", []))
    CatalogService.seed_sellers(data.get("sellers", []))
    CatalogService.seed_products(data.get("products", []))
    CatalogService.seed_reviews(data.get("reviews", []))
    OrderEngine.seed_orders(data.get("orders", []))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("MARKETPLACEOS_PORT", 8021))
    debug = os.environ.get("MARKETPLACEOS_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
