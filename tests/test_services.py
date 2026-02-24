"""Tests for service layer -- CatalogService and OrderEngine."""

import pytest

from services.catalog import CatalogService
from services.order_engine import OrderEngine


class TestCatalogService:
    """Test CatalogService methods."""

    def test_list_products_pagination(self, app, seed_data):
        """list_products returns paginated results."""
        with app.app_context():
            result = CatalogService.list_products(page=1, per_page=2)
            assert result["per_page"] == 2
            assert len(result["products"]) <= 2
            assert result["total"] >= 4

    def test_search_products_text(self, app, seed_data):
        """search_products matches by text."""
        with app.app_context():
            result = CatalogService.search_products("keyboard")
            assert result["total"] >= 1
            assert any("Keyboard" in p["name"] for p in result["products"])

    def test_search_products_price_range(self, app, seed_data):
        """search_products respects price range filters."""
        with app.app_context():
            result = CatalogService.search_products("", min_price=30, max_price=50)
            assert all(p["price"] >= 30 for p in result["products"])
            assert all(p["price"] <= 50 for p in result["products"])

    def test_get_featured_products(self, app, seed_data):
        """get_featured_products returns only featured items."""
        with app.app_context():
            featured = CatalogService.get_featured_products()
            assert len(featured) >= 1
            assert all(p["is_featured"] for p in featured)

    def test_add_review_updates_rating(self, app, seed_data):
        """Adding a review recalculates product rating."""
        with app.app_context():
            from models.schemas import Product
            product = Product.query.get(1)
            old_count = product.review_count
            review, err = CatalogService.add_review(
                product_id=1, reviewer_name="Tester", rating=5,
                title="Perfect", body="Absolutely perfect.",
            )
            assert err is None
            assert review["rating"] == 5
            product = Product.query.get(1)
            assert product.review_count == old_count + 1

    def test_low_stock_products(self, app, seed_data):
        """get_low_stock_products finds items with low inventory."""
        with app.app_context():
            low = CatalogService.get_low_stock_products(threshold=5)
            assert len(low) >= 1
            assert all(p["inventory_count"] <= 5 for p in low)

    def test_register_seller(self, app, db):
        """register_seller creates a new seller."""
        with app.app_context():
            seller, err = CatalogService.register_seller(
                name="Service Test", store_name="Service Store", email="svc@test.com",
            )
            assert err is None
            assert seller["store_name"] == "Service Store"

    def test_platform_stats(self, app, seed_data):
        """get_platform_stats returns aggregate metrics."""
        with app.app_context():
            stats = CatalogService.get_platform_stats()
            assert stats["total_products"] >= 4
            assert stats["total_sellers"] >= 2
            assert "gmv" in stats


class TestOrderEngine:
    """Test OrderEngine methods."""

    def test_add_to_cart(self, app, seed_data):
        """add_to_cart adds product to session cart."""
        with app.app_context():
            cart, err = OrderEngine.add_to_cart("svc-cart", 1, 2)
            assert err is None
            assert cart["item_count"] == 1
            assert cart["items"][0]["quantity"] == 2

    def test_add_to_cart_duplicate_increases_qty(self, app, seed_data):
        """Adding same product increases quantity."""
        with app.app_context():
            OrderEngine.add_to_cart("dup-cart", 1, 1)
            cart, err = OrderEngine.add_to_cart("dup-cart", 1, 2)
            assert err is None
            assert cart["items"][0]["quantity"] == 3

    def test_remove_from_cart(self, app, seed_data):
        """remove_from_cart removes the item."""
        with app.app_context():
            OrderEngine.add_to_cart("rm-cart", 1, 1)
            cart, err = OrderEngine.remove_from_cart("rm-cart", 1)
            assert err is None
            assert cart["item_count"] == 0

    def test_clear_cart(self, app, seed_data):
        """clear_cart empties the entire cart."""
        with app.app_context():
            OrderEngine.add_to_cart("clear-cart", 1, 1)
            OrderEngine.add_to_cart("clear-cart", 2, 3)
            cart = OrderEngine.clear_cart("clear-cart")
            assert cart["item_count"] == 0

    def test_place_order_success(self, app, seed_data):
        """place_order creates order from cart."""
        with app.app_context():
            OrderEngine.add_to_cart("place-cart", 1, 1)
            order, err = OrderEngine.place_order(
                session_id="place-cart",
                customer_name="Test Buyer",
                customer_email="buyer@test.com",
            )
            assert err is None
            assert "order_number" in order
            assert order["customer_name"] == "Test Buyer"
            assert order["total"] > 0

    def test_place_order_empty_cart(self, app, db):
        """place_order rejects empty cart."""
        with app.app_context():
            order, err = OrderEngine.place_order(
                session_id="empty-cart",
                customer_name="Nobody",
                customer_email="nobody@test.com",
            )
            assert order is None
            assert "empty" in err.lower()

    def test_order_status_invalid_transition(self, app, seed_data):
        """update_order_status rejects invalid transitions."""
        with app.app_context():
            from models.schemas import Order
            order = Order.query.first()
            if order and order.status == "delivered":
                result, err = OrderEngine.update_order_status(order.id, "pending")
                assert err is not None
                assert "Cannot transition" in err

    def test_generate_order_number(self, app, db):
        """_generate_order_number creates unique order numbers."""
        with app.app_context():
            num1 = OrderEngine._generate_order_number()
            num2 = OrderEngine._generate_order_number()
            assert num1.startswith("MKT-")
            assert num1 != num2
