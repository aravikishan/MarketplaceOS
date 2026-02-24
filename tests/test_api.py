"""Tests for REST API endpoints."""

import json

import pytest


class TestHealthAPI:
    """Test health check endpoint."""

    def test_health_check(self, client, db):
        """GET /api/health returns healthy status."""
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "healthy"
        assert data["service"] == "MarketplaceOS"


class TestCategoryAPI:
    """Test category API endpoints."""

    def test_list_categories_empty(self, client, db):
        """GET /api/categories returns empty list when no data."""
        resp = client.get("/api/categories")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "categories" in data
        assert data["count"] == 0

    def test_list_categories_with_data(self, client, seed_data):
        """GET /api/categories returns seeded categories."""
        resp = client.get("/api/categories")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["count"] >= 3

    def test_create_category(self, client, db):
        """POST /api/categories creates a category."""
        resp = client.post("/api/categories", json={
            "name": "Test Category", "slug": "test-category",
            "description": "A test category",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["name"] == "Test Category"
        assert data["slug"] == "test-category"

    def test_create_category_duplicate_slug(self, client, db):
        """POST /api/categories rejects duplicate slug."""
        client.post("/api/categories", json={"name": "Cat1", "slug": "dup-slug"})
        resp = client.post("/api/categories", json={"name": "Cat2", "slug": "dup-slug"})
        assert resp.status_code == 400

    def test_get_category_not_found(self, client, db):
        """GET /api/categories/999 returns 404."""
        resp = client.get("/api/categories/999")
        assert resp.status_code == 404


class TestProductAPI:
    """Test product API endpoints."""

    def test_list_products_empty(self, client, db):
        """GET /api/products returns empty list when no data."""
        resp = client.get("/api/products")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] == 0

    def test_list_products_with_data(self, client, seed_data):
        """GET /api/products returns seeded products."""
        resp = client.get("/api/products")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 4

    def test_get_product_detail(self, client, seed_data):
        """GET /api/products/1 returns product with reviews."""
        resp = client.get("/api/products/1")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["name"] == "Wireless Mouse"
        assert "reviews" in data

    def test_get_product_not_found(self, client, db):
        """GET /api/products/999 returns 404."""
        resp = client.get("/api/products/999")
        assert resp.status_code == 404

    def test_search_products(self, client, seed_data):
        """GET /api/products/search returns matching products."""
        resp = client.get("/api/products/search?q=mouse")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        assert any("Mouse" in p["name"] for p in data["products"])

    def test_featured_products(self, client, seed_data):
        """GET /api/products/featured returns featured products."""
        resp = client.get("/api/products/featured")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["count"] >= 1
        assert all(p["is_featured"] for p in data["products"])

    def test_create_product(self, client, seed_data):
        """POST /api/products creates a new product."""
        resp = client.post("/api/products", json={
            "seller_id": 1, "name": "New Product", "slug": "new-product",
            "description": "Test product", "price": 19.99, "sku": "NP005",
            "category_id": 1, "inventory_count": 25,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["name"] == "New Product"
        assert data["price"] == 19.99


class TestSellerAPI:
    """Test seller API endpoints."""

    def test_list_sellers(self, client, seed_data):
        """GET /api/sellers returns sellers."""
        resp = client.get("/api/sellers")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 2

    def test_get_seller_detail(self, client, seed_data):
        """GET /api/sellers/1 returns seller with products."""
        resp = client.get("/api/sellers/1")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["store_name"] == "Alice Tech"
        assert "products" in data

    def test_register_seller(self, client, db):
        """POST /api/sellers registers a new seller."""
        resp = client.post("/api/sellers", json={
            "name": "New Seller", "store_name": "New Store", "email": "new@test.com",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["store_name"] == "New Store"

    def test_register_seller_duplicate_email(self, client, seed_data):
        """POST /api/sellers rejects duplicate email."""
        resp = client.post("/api/sellers", json={
            "name": "Dup Seller", "store_name": "Dup Store", "email": "alice@test.com",
        })
        assert resp.status_code == 400

    def test_seller_stats(self, client, seed_data):
        """GET /api/sellers/1/stats returns statistics."""
        resp = client.get("/api/sellers/1/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "total_revenue" in data
        assert "active_products" in data


class TestCartAPI:
    """Test cart API endpoints."""

    def test_get_empty_cart(self, client, db):
        """GET /api/cart/<session> returns empty cart."""
        resp = client.get("/api/cart/test-session")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["item_count"] == 0

    def test_add_to_cart(self, client, seed_data):
        """POST /api/cart/<session>/add adds item to cart."""
        resp = client.post("/api/cart/cart-test-session/add", json={
            "product_id": 1, "quantity": 2,
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["item_count"] == 1
        assert data["items"][0]["quantity"] == 2

    def test_update_cart_quantity(self, client, seed_data):
        """PUT /api/cart/<session>/update updates item quantity."""
        client.post("/api/cart/upd-session/add", json={"product_id": 1, "quantity": 1})
        resp = client.put("/api/cart/upd-session/update", json={
            "product_id": 1, "quantity": 5,
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["items"][0]["quantity"] == 5

    def test_remove_from_cart(self, client, seed_data):
        """DELETE /api/cart/<session>/remove removes item from cart."""
        client.post("/api/cart/rm-session/add", json={"product_id": 1, "quantity": 1})
        resp = client.delete("/api/cart/rm-session/remove", json={"product_id": 1})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["item_count"] == 0


class TestOrderAPI:
    """Test order API endpoints."""

    def test_place_order(self, client, seed_data):
        """POST /api/orders places an order from cart."""
        # Add items to cart
        client.post("/api/cart/order-test/add", json={"product_id": 1, "quantity": 1})
        resp = client.post("/api/orders", json={
            "session_id": "order-test",
            "customer_name": "John Doe",
            "customer_email": "john@test.com",
            "shipping_address": "123 Test St",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "order_number" in data
        assert data["customer_name"] == "John Doe"

    def test_place_order_empty_cart(self, client, db):
        """POST /api/orders rejects empty cart."""
        resp = client.post("/api/orders", json={
            "session_id": "empty-session",
            "customer_name": "Nobody",
            "customer_email": "nobody@test.com",
        })
        assert resp.status_code == 400

    def test_list_orders(self, client, seed_data):
        """GET /api/orders returns order list."""
        resp = client.get("/api/orders?session_id=test-session")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "orders" in data

    def test_update_order_status(self, client, seed_data):
        """PUT /api/orders/<id>/status transitions order status."""
        # The seeded order is 'delivered', which has no valid transitions
        # Create a pending order first
        client.post("/api/cart/status-test/add", json={"product_id": 1, "quantity": 1})
        order_resp = client.post("/api/orders", json={
            "session_id": "status-test",
            "customer_name": "Status Test",
            "customer_email": "status@test.com",
        })
        order_data = order_resp.get_json()
        order_id = order_data["id"]
        current_status = order_data["status"]

        # If status is "paid" (payment succeeded), try to ship
        if current_status == "paid":
            resp = client.put(f"/api/orders/{order_id}/status", json={"status": "shipped"})
            assert resp.status_code == 200
            data = resp.get_json()
            assert data["status"] == "shipped"
        else:
            # Status is "pending" (payment failed), try to cancel
            resp = client.put(f"/api/orders/{order_id}/status", json={"status": "cancelled"})
            assert resp.status_code == 200
            data = resp.get_json()
            assert data["status"] == "cancelled"


class TestReviewAPI:
    """Test review API endpoints."""

    def test_add_review(self, client, seed_data):
        """POST /api/products/<id>/reviews adds a review."""
        resp = client.post("/api/products/1/reviews", json={
            "reviewer_name": "Test User",
            "rating": 4,
            "title": "Good product",
            "body": "I liked it.",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["rating"] == 4
        assert data["reviewer_name"] == "Test User"

    def test_add_review_invalid_rating(self, client, seed_data):
        """POST /api/products/<id>/reviews rejects invalid rating."""
        resp = client.post("/api/products/1/reviews", json={
            "reviewer_name": "Bad Reviewer",
            "rating": 10,
        })
        assert resp.status_code == 400

    def test_list_reviews(self, client, seed_data):
        """GET /api/products/<id>/reviews returns reviews."""
        resp = client.get("/api/products/1/reviews")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "reviews" in data
        assert data["total"] >= 2


class TestDashboardAPI:
    """Test platform dashboard endpoint."""

    def test_platform_stats(self, client, seed_data):
        """GET /api/dashboard/stats returns platform statistics."""
        resp = client.get("/api/dashboard/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "total_products" in data
        assert "total_sellers" in data
        assert "gmv" in data
        assert "total_orders" in data
        assert "top_products" in data
