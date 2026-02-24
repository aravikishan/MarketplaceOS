"""Tests for SQLAlchemy models."""

import pytest

from models.schemas import Seller, Product, Category, Order, OrderItem, Review, CartItem
from models.database import db as _db


class TestSellerModel:
    """Test the Seller model."""

    def test_create_seller(self, app, db):
        """Seller can be created and serialized."""
        with app.app_context():
            seller = Seller(
                name="Test Vendor", store_name="Test Store",
                email="vendor@test.com", description="A test store",
            )
            db.session.add(seller)
            db.session.commit()
            data = seller.to_dict()
            assert data["store_name"] == "Test Store"
            assert data["is_active"] is True
            assert data["rating"] == 0.0

    def test_seller_defaults(self, app, db):
        """Seller has correct default values."""
        with app.app_context():
            seller = Seller(name="Defaults", store_name="Defaults Store", email="def@test.com")
            db.session.add(seller)
            db.session.commit()
            assert seller.total_sales == 0
            assert seller.total_revenue == 0.0
            assert seller.is_active is True


class TestProductModel:
    """Test the Product model."""

    def test_create_product(self, app, db):
        """Product can be created with seller and category."""
        with app.app_context():
            cat = Category(name="Test Cat", slug="test-cat")
            seller = Seller(name="S1", store_name="S1 Store", email="s1@test.com")
            db.session.add_all([cat, seller])
            db.session.commit()
            product = Product(
                name="Test Item", slug="test-item", price=19.99,
                sku="TST001", seller_id=seller.id, category_id=cat.id,
                inventory_count=10,
            )
            db.session.add(product)
            db.session.commit()
            data = product.to_dict()
            assert data["price"] == 19.99
            assert data["sku"] == "TST001"
            assert data["inventory_count"] == 10

    def test_product_summary(self, app, db):
        """Product summary has expected fields."""
        with app.app_context():
            cat = Category(name="Sum Cat", slug="sum-cat")
            seller = Seller(name="S2", store_name="S2 Store", email="s2@test.com")
            db.session.add_all([cat, seller])
            db.session.commit()
            product = Product(
                name="Summary Item", slug="summary-item", price=49.99,
                sku="SUM001", seller_id=seller.id, category_id=cat.id,
            )
            db.session.add(product)
            db.session.commit()
            summary = product.to_summary()
            assert "name" in summary
            assert "price" in summary
            assert "seller_name" in summary
            assert "description" not in summary  # summary omits description


class TestOrderModel:
    """Test the Order model."""

    def test_create_order(self, app, db):
        """Order can be created and serialized."""
        with app.app_context():
            order = Order(
                order_number="TEST-001",
                session_id="test-sess",
                customer_name="Test Customer",
                customer_email="cust@test.com",
                subtotal=99.99,
                tax=8.0,
                total=107.99,
            )
            db.session.add(order)
            db.session.commit()
            data = order.to_dict()
            assert data["order_number"] == "TEST-001"
            assert data["status"] == "pending"
            assert data["total"] == 107.99

    def test_order_summary(self, app, db):
        """Order summary has expected fields."""
        with app.app_context():
            order = Order(
                order_number="SUM-001",
                session_id="sum-sess",
                customer_name="Sum Customer",
                customer_email="sum@test.com",
                total=50.0,
            )
            db.session.add(order)
            db.session.commit()
            summary = order.to_summary()
            assert "order_number" in summary
            assert "status" in summary
            assert "total" in summary
