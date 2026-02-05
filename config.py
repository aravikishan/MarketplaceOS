"""Application configuration for MarketplaceOS."""

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("MARKETPLACEOS_PORT", 8021))
DEBUG = os.environ.get("MARKETPLACEOS_DEBUG", "false").lower() == "true"

# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "marketplaceos.db")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATABASE_PATH}"
)

# Application
APP_NAME = "MarketplaceOS"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "E-commerce marketplace backend with product catalog, orders, and seller management"

# Marketplace settings
MAX_CART_ITEMS = int(os.environ.get("MAX_CART_ITEMS", "50"))
MAX_REVIEW_LENGTH = int(os.environ.get("MAX_REVIEW_LENGTH", "2000"))
MIN_REVIEW_RATING = 1
MAX_REVIEW_RATING = 5
DEFAULT_PAGE_SIZE = int(os.environ.get("DEFAULT_PAGE_SIZE", "20"))
MAX_PAGE_SIZE = int(os.environ.get("MAX_PAGE_SIZE", "100"))

# Order statuses (workflow)
ORDER_STATUSES = ["pending", "paid", "shipped", "delivered", "cancelled"]
VALID_TRANSITIONS = {
    "pending": ["paid", "cancelled"],
    "paid": ["shipped", "cancelled"],
    "shipped": ["delivered"],
    "delivered": [],
    "cancelled": [],
}

# Payment simulation
PAYMENT_SUCCESS_RATE = float(os.environ.get("PAYMENT_SUCCESS_RATE", "0.90"))

# Inventory
LOW_STOCK_THRESHOLD = int(os.environ.get("LOW_STOCK_THRESHOLD", "10"))

# Testing flag
TESTING = False
