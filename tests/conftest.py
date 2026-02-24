"""Pytest fixtures for MarketplaceOS tests."""

import pytest

from app import create_app
from models.database import db as _db


@pytest.fixture(scope="session")
def app():
    """Create application for testing."""
    app = create_app(testing=True)
    yield app


@pytest.fixture(scope="session")
def client(app):
    """Create a test client."""
    return app.test_client()


@pytest.fixture(scope="function")
def db(app):
    """Provide a clean database for each test."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def seed_data(app, db):
    """Seed the database with test data."""
    with app.app_context():
        from services.catalog import CatalogService
        from services.order_engine import OrderEngine

        # Seed categories
        CatalogService.seed_categories([
            {"name": "Electronics", "slug": "electronics", "description": "Electronic devices", "icon": "", "display_order": 1},
            {"name": "Books", "slug": "books", "description": "Books and literature", "icon": "", "display_order": 2},
            {"name": "Clothing", "slug": "clothing", "description": "Apparel and fashion", "icon": "", "display_order": 3},
        ])

        # Seed sellers
        CatalogService.seed_sellers([
            {"name": "Alice Johnson", "store_name": "Alice Tech", "email": "alice@test.com", "description": "Tech gadgets", "rating": 4.5, "total_sales": 100},
            {"name": "Bob Smith", "store_name": "Bob Books", "email": "bob@test.com", "description": "Book store", "rating": 4.2, "total_sales": 80},
        ])

        # Seed products
        CatalogService.seed_products([
            {"name": "Wireless Mouse", "slug": "wireless-mouse", "description": "Ergonomic wireless mouse", "price": 29.99, "sku": "WM001", "inventory_count": 50, "seller_id": 1, "category_id": 1, "is_featured": True, "rating": 4.3, "review_count": 10, "total_sold": 45},
            {"name": "USB Keyboard", "slug": "usb-keyboard", "description": "Mechanical USB keyboard", "price": 79.99, "sku": "KB002", "inventory_count": 30, "seller_id": 1, "category_id": 1, "rating": 4.7, "review_count": 5, "total_sold": 20},
            {"name": "Python Handbook", "slug": "python-handbook", "description": "Complete Python programming guide", "price": 39.99, "sku": "BK003", "inventory_count": 100, "seller_id": 2, "category_id": 2, "is_featured": True, "rating": 4.8, "review_count": 25, "total_sold": 60},
            {"name": "Low Stock Item", "slug": "low-stock-item", "description": "Item with low inventory", "price": 9.99, "sku": "LS004", "inventory_count": 3, "seller_id": 1, "category_id": 1, "rating": 3.5, "review_count": 2, "total_sold": 5},
        ])

        # Seed reviews
        CatalogService.seed_reviews([
            {"product_id": 1, "reviewer_name": "Charlie", "rating": 5, "title": "Great mouse!", "body": "Works perfectly.", "is_verified_purchase": True},
            {"product_id": 1, "reviewer_name": "Diana", "rating": 4, "title": "Good value", "body": "Nice for the price."},
            {"product_id": 3, "reviewer_name": "Eve", "rating": 5, "title": "Excellent book", "body": "Very comprehensive.", "is_verified_purchase": True},
        ])

        # Seed orders
        OrderEngine.seed_orders([
            {
                "order_number": "MKT-20240101-SEED01",
                "session_id": "test-session",
                "customer_name": "Test Customer",
                "customer_email": "customer@test.com",
                "status": "delivered",
                "subtotal": 109.98,
                "tax": 8.80,
                "shipping_cost": 0.0,
                "total": 118.78,
                "payment_status": "paid",
                "items": [
                    {"product_id": 1, "seller_id": 1, "product_name": "Wireless Mouse", "quantity": 2, "unit_price": 29.99, "line_total": 59.98},
                    {"product_id": 3, "seller_id": 2, "product_name": "Python Handbook", "quantity": 1, "unit_price": 39.99, "line_total": 39.99},
                ],
            },
        ])

        yield db
