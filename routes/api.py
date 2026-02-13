"""REST API routes for MarketplaceOS.

Provides endpoints for products, sellers, orders, cart, reviews,
categories, and search.
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from services.catalog import CatalogService
from services.order_engine import OrderEngine

api_bp = Blueprint("api", __name__, url_prefix="/api")


# ------------------------------------------------------------------
# Health check
# ------------------------------------------------------------------

@api_bp.route("/health")
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "MarketplaceOS"})


# ------------------------------------------------------------------
# Categories
# ------------------------------------------------------------------

@api_bp.route("/categories")
def list_categories():
    """GET /api/categories -- list all categories."""
    categories = CatalogService.list_categories()
    return jsonify({"categories": categories, "count": len(categories)})


@api_bp.route("/categories/<int:category_id>")
def get_category(category_id):
    """GET /api/categories/<id> -- get category detail."""
    cat = CatalogService.get_category(category_id)
    if not cat:
        return jsonify({"error": "Category not found"}), 404
    return jsonify(cat)


@api_bp.route("/categories", methods=["POST"])
def create_category():
    """POST /api/categories -- create a new category."""
    data = request.get_json(force=True)
    name = data.get("name", "").strip()
    slug = data.get("slug", "").strip()
    if not name or not slug:
        return jsonify({"error": "name and slug are required"}), 400
    cat, error = CatalogService.create_category(
        name=name,
        slug=slug,
        description=data.get("description", ""),
        icon=data.get("icon", ""),
        parent_id=data.get("parent_id"),
        display_order=data.get("display_order", 0),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(cat), 201


# ------------------------------------------------------------------
# Products
# ------------------------------------------------------------------

@api_bp.route("/products")
def list_products():
    """GET /api/products -- list products with pagination and filters."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", None, type=int)
    category_id = request.args.get("category_id", None, type=int)
    seller_id = request.args.get("seller_id", None, type=int)
    sort_by = request.args.get("sort_by", "created_at")
    sort_order = request.args.get("sort_order", "desc")
    featured = request.args.get("featured", "").lower() == "true"

    result = CatalogService.list_products(
        page=page, per_page=per_page, category_id=category_id,
        seller_id=seller_id, sort_by=sort_by, sort_order=sort_order,
        featured_only=featured,
    )
    return jsonify(result)


@api_bp.route("/products/search")
def search_products():
    """GET /api/products/search -- search products by text with filters."""
    q = request.args.get("q", "")
    category_id = request.args.get("category_id", None, type=int)
    min_price = request.args.get("min_price", None, type=float)
    max_price = request.args.get("max_price", None, type=float)
    sort_by = request.args.get("sort_by", "relevance")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", None, type=int)

    result = CatalogService.search_products(
        query_text=q, category_id=category_id,
        min_price=min_price, max_price=max_price,
        sort_by=sort_by, page=page, per_page=per_page,
    )
    return jsonify(result)


@api_bp.route("/products/featured")
def featured_products():
    """GET /api/products/featured -- get featured products."""
    limit = request.args.get("limit", 8, type=int)
    products = CatalogService.get_featured_products(limit=limit)
    return jsonify({"products": products, "count": len(products)})


@api_bp.route("/products/top")
def top_products():
    """GET /api/products/top -- get top selling products."""
    limit = request.args.get("limit", 10, type=int)
    products = CatalogService.get_top_products(limit=limit)
    return jsonify({"products": products, "count": len(products)})


@api_bp.route("/products/<int:product_id>")
def get_product(product_id):
    """GET /api/products/<id> -- get product detail."""
    product = CatalogService.get_product(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product)


@api_bp.route("/products", methods=["POST"])
def create_product():
    """POST /api/products -- create a new product listing."""
    data = request.get_json(force=True)
    required = ["seller_id", "name", "slug", "price", "sku", "category_id"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"'{field}' is required"}), 400

    product, error = CatalogService.create_product(
        seller_id=data["seller_id"],
        name=data["name"],
        slug=data["slug"],
        description=data.get("description", ""),
        price=data["price"],
        sku=data["sku"],
        category_id=data["category_id"],
        inventory_count=data.get("inventory_count", 0),
        image_url=data.get("image_url", ""),
        compare_at_price=data.get("compare_at_price"),
        is_featured=data.get("is_featured", False),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(product), 201


@api_bp.route("/products/<int:product_id>/inventory", methods=["PUT"])
def update_inventory(product_id):
    """PUT /api/products/<id>/inventory -- update product inventory."""
    data = request.get_json(force=True)
    count = data.get("inventory_count")
    if count is None:
        return jsonify({"error": "'inventory_count' is required"}), 400
    product, error = CatalogService.update_inventory(product_id, count)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(product)


@api_bp.route("/products/low-stock")
def low_stock_products():
    """GET /api/products/low-stock -- get products with low inventory."""
    seller_id = request.args.get("seller_id", None, type=int)
    threshold = request.args.get("threshold", None, type=int)
    products = CatalogService.get_low_stock_products(seller_id=seller_id, threshold=threshold)
    return jsonify({"products": products, "count": len(products)})


# ------------------------------------------------------------------
# Reviews
# ------------------------------------------------------------------

@api_bp.route("/products/<int:product_id>/reviews")
def list_reviews(product_id):
    """GET /api/products/<id>/reviews -- list product reviews."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    result = CatalogService.get_reviews(product_id, page=page, per_page=per_page)
    return jsonify(result)


@api_bp.route("/products/<int:product_id>/reviews", methods=["POST"])
def add_review(product_id):
    """POST /api/products/<id>/reviews -- add a product review."""
    data = request.get_json(force=True)
    reviewer_name = data.get("reviewer_name", "").strip()
    rating = data.get("rating")
    if not reviewer_name or rating is None:
        return jsonify({"error": "reviewer_name and rating are required"}), 400
    review, error = CatalogService.add_review(
        product_id=product_id,
        reviewer_name=reviewer_name,
        rating=int(rating),
        title=data.get("title", ""),
        body=data.get("body", ""),
        is_verified_purchase=data.get("is_verified_purchase", False),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(review), 201


# ------------------------------------------------------------------
# Sellers
# ------------------------------------------------------------------

@api_bp.route("/sellers")
def list_sellers():
    """GET /api/sellers -- list all sellers."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    result = CatalogService.list_sellers(page=page, per_page=per_page)
    return jsonify(result)


@api_bp.route("/sellers/<int:seller_id>")
def get_seller(seller_id):
    """GET /api/sellers/<id> -- get seller detail with products."""
    seller = CatalogService.get_seller(seller_id)
    if not seller:
        return jsonify({"error": "Seller not found"}), 404
    return jsonify(seller)


@api_bp.route("/sellers", methods=["POST"])
def register_seller():
    """POST /api/sellers -- register a new seller."""
    data = request.get_json(force=True)
    required = ["name", "store_name", "email"]
    for field in required:
        if not data.get(field, "").strip():
            return jsonify({"error": f"'{field}' is required"}), 400
    seller, error = CatalogService.register_seller(
        name=data["name"].strip(),
        store_name=data["store_name"].strip(),
        email=data["email"].strip(),
        description=data.get("description", ""),
        logo_url=data.get("logo_url", ""),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(seller), 201


@api_bp.route("/sellers/<int:seller_id>", methods=["PUT"])
def update_seller(seller_id):
    """PUT /api/sellers/<id> -- update seller profile."""
    data = request.get_json(force=True)
    seller, error = CatalogService.update_seller(seller_id, **data)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(seller)


@api_bp.route("/sellers/<int:seller_id>/stats")
def seller_stats(seller_id):
    """GET /api/sellers/<id>/stats -- get seller sales statistics."""
    stats = CatalogService.get_seller_stats(seller_id)
    if not stats:
        return jsonify({"error": "Seller not found"}), 404
    return jsonify(stats)


# ------------------------------------------------------------------
# Cart
# ------------------------------------------------------------------

@api_bp.route("/cart/<session_id>")
def get_cart(session_id):
    """GET /api/cart/<session_id> -- get cart contents."""
    cart = OrderEngine.get_cart(session_id)
    return jsonify(cart)


@api_bp.route("/cart/<session_id>/add", methods=["POST"])
def add_to_cart(session_id):
    """POST /api/cart/<session_id>/add -- add item to cart."""
    data = request.get_json(force=True)
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)
    if not product_id:
        return jsonify({"error": "'product_id' is required"}), 400
    cart, error = OrderEngine.add_to_cart(session_id, product_id, quantity)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(cart)


@api_bp.route("/cart/<session_id>/update", methods=["PUT"])
def update_cart_item(session_id):
    """PUT /api/cart/<session_id>/update -- update cart item quantity."""
    data = request.get_json(force=True)
    product_id = data.get("product_id")
    quantity = data.get("quantity")
    if product_id is None or quantity is None:
        return jsonify({"error": "product_id and quantity are required"}), 400
    cart, error = OrderEngine.update_cart_item(session_id, product_id, quantity)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(cart)


@api_bp.route("/cart/<session_id>/remove", methods=["DELETE"])
def remove_from_cart(session_id):
    """DELETE /api/cart/<session_id>/remove -- remove item from cart."""
    data = request.get_json(force=True)
    product_id = data.get("product_id")
    if not product_id:
        return jsonify({"error": "'product_id' is required"}), 400
    cart, error = OrderEngine.remove_from_cart(session_id, product_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(cart)


@api_bp.route("/cart/<session_id>/clear", methods=["DELETE"])
def clear_cart(session_id):
    """DELETE /api/cart/<session_id>/clear -- clear entire cart."""
    cart = OrderEngine.clear_cart(session_id)
    return jsonify(cart)


# ------------------------------------------------------------------
# Orders
# ------------------------------------------------------------------

@api_bp.route("/orders")
def list_orders():
    """GET /api/orders -- list orders with optional filters."""
    session_id = request.args.get("session_id")
    seller_id = request.args.get("seller_id", None, type=int)
    status = request.args.get("status")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    result = OrderEngine.list_orders(
        session_id=session_id, seller_id=seller_id,
        status=status, page=page, per_page=per_page,
    )
    return jsonify(result)


@api_bp.route("/orders/<int:order_id>")
def get_order(order_id):
    """GET /api/orders/<id> -- get full order details."""
    order = OrderEngine.get_order(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order)


@api_bp.route("/orders/by-number/<order_number>")
def get_order_by_number(order_number):
    """GET /api/orders/by-number/<number> -- look up order by number."""
    order = OrderEngine.get_order_by_number(order_number)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order)


@api_bp.route("/orders", methods=["POST"])
def place_order():
    """POST /api/orders -- place order from cart."""
    data = request.get_json(force=True)
    session_id = data.get("session_id", "").strip()
    customer_name = data.get("customer_name", "").strip()
    customer_email = data.get("customer_email", "").strip()
    if not session_id or not customer_name or not customer_email:
        return jsonify({"error": "session_id, customer_name, and customer_email are required"}), 400
    order, error = OrderEngine.place_order(
        session_id=session_id,
        customer_name=customer_name,
        customer_email=customer_email,
        shipping_address=data.get("shipping_address", ""),
        payment_method=data.get("payment_method", "card"),
        notes=data.get("notes", ""),
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order), 201


@api_bp.route("/orders/<int:order_id>/status", methods=["PUT"])
def update_order_status(order_id):
    """PUT /api/orders/<id>/status -- update order status."""
    data = request.get_json(force=True)
    new_status = data.get("status", "").strip()
    if not new_status:
        return jsonify({"error": "'status' is required"}), 400
    order, error = OrderEngine.update_order_status(order_id, new_status)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(order)


@api_bp.route("/orders/<int:order_id>/retry-payment", methods=["POST"])
def retry_payment(order_id):
    """POST /api/orders/<id>/retry-payment -- retry failed payment."""
    result, error = OrderEngine.retry_payment(order_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(result)


# ------------------------------------------------------------------
# Platform dashboard
# ------------------------------------------------------------------

@api_bp.route("/dashboard/stats")
def platform_stats():
    """GET /api/dashboard/stats -- platform-wide statistics."""
    stats = CatalogService.get_platform_stats()
    return jsonify(stats)
