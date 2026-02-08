"""Catalog service -- product search, filtering, category management, inventory.

Handles all product catalog operations: browsing, searching, filtering,
category hierarchy, inventory updates, and product reviews.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_

from models.database import db
from models.schemas import Product, Category, Seller, Review
import config


class CatalogService:
    """Service layer for marketplace catalog operations."""

    # ------------------------------------------------------------------
    # Category management
    # ------------------------------------------------------------------

    @staticmethod
    def list_categories():
        """Return all categories ordered by display_order."""
        cats = Category.query.order_by(Category.display_order, Category.name).all()
        return [c.to_dict() for c in cats]

    @staticmethod
    def get_category(category_id):
        """Return a single category by id."""
        cat = Category.query.get(category_id)
        if not cat:
            return None
        result = cat.to_dict()
        result["products"] = [
            p.to_summary() for p in cat.products.filter_by(is_active=True).all()
        ]
        return result

    @staticmethod
    def get_category_by_slug(slug):
        """Return a single category by slug."""
        cat = Category.query.filter_by(slug=slug).first()
        if not cat:
            return None
        return cat.to_dict()

    @staticmethod
    def create_category(name, slug, description="", icon="", parent_id=None, display_order=0):
        """Create a new product category."""
        existing = Category.query.filter_by(slug=slug).first()
        if existing:
            return None, "Category with this slug already exists"
        cat = Category(
            name=name,
            slug=slug,
            description=description,
            icon=icon,
            parent_id=parent_id,
            display_order=display_order,
        )
        db.session.add(cat)
        db.session.commit()
        return cat.to_dict(), None

    # ------------------------------------------------------------------
    # Product browsing and search
    # ------------------------------------------------------------------

    @staticmethod
    def list_products(page=1, per_page=None, category_id=None, seller_id=None,
                      sort_by="created_at", sort_order="desc", featured_only=False):
        """List products with filtering, sorting, and pagination."""
        if per_page is None:
            per_page = config.DEFAULT_PAGE_SIZE
        per_page = min(per_page, config.MAX_PAGE_SIZE)

        query = Product.query.filter_by(is_active=True)

        if category_id:
            query = query.filter_by(category_id=category_id)
        if seller_id:
            query = query.filter_by(seller_id=seller_id)
        if featured_only:
            query = query.filter_by(is_featured=True)

        # Sorting
        sort_column = getattr(Product, sort_by, Product.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        total = query.count()
        products = query.offset((page - 1) * per_page).limit(per_page).all()

        return {
            "products": [p.to_summary() for p in products],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }

    @staticmethod
    def search_products(query_text, category_id=None, min_price=None,
                        max_price=None, sort_by="relevance", page=1, per_page=None):
        """Search products by text with optional filters."""
        if per_page is None:
            per_page = config.DEFAULT_PAGE_SIZE
        per_page = min(per_page, config.MAX_PAGE_SIZE)

        q = Product.query.filter_by(is_active=True)

        if query_text:
            search_term = f"%{query_text.lower()}%"
            q = q.filter(
                or_(
                    Product.name.ilike(search_term),
                    Product.description.ilike(search_term),
                    Product.sku.ilike(search_term),
                )
            )

        if category_id:
            q = q.filter_by(category_id=category_id)
        if min_price is not None:
            q = q.filter(Product.price >= min_price)
        if max_price is not None:
            q = q.filter(Product.price <= max_price)

        # Sorting
        if sort_by == "price_asc":
            q = q.order_by(Product.price.asc())
        elif sort_by == "price_desc":
            q = q.order_by(Product.price.desc())
        elif sort_by == "rating":
            q = q.order_by(Product.rating.desc())
        elif sort_by == "newest":
            q = q.order_by(Product.created_at.desc())
        elif sort_by == "best_selling":
            q = q.order_by(Product.total_sold.desc())
        else:
            # Default: relevance (by name match quality, then rating)
            q = q.order_by(Product.rating.desc(), Product.total_sold.desc())

        total = q.count()
        products = q.offset((page - 1) * per_page).limit(per_page).all()

        return {
            "products": [p.to_summary() for p in products],
            "query": query_text,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }

    @staticmethod
    def get_product(product_id):
        """Return full product detail including reviews."""
        product = Product.query.get(product_id)
        if not product or not product.is_active:
            return None
        result = product.to_dict()
        reviews = Review.query.filter_by(product_id=product_id)\
            .order_by(Review.created_at.desc()).limit(20).all()
        result["reviews"] = [r.to_dict() for r in reviews]
        return result

    @staticmethod
    def get_product_by_slug(slug):
        """Return full product detail by slug."""
        product = Product.query.filter_by(slug=slug, is_active=True).first()
        if not product:
            return None
        result = product.to_dict()
        reviews = Review.query.filter_by(product_id=product.id)\
            .order_by(Review.created_at.desc()).limit(20).all()
        result["reviews"] = [r.to_dict() for r in reviews]
        return result

    @staticmethod
    def get_featured_products(limit=8):
        """Return featured products for the homepage."""
        products = Product.query.filter_by(is_active=True, is_featured=True)\
            .order_by(Product.rating.desc()).limit(limit).all()
        return [p.to_summary() for p in products]

    @staticmethod
    def get_top_products(limit=10):
        """Return top selling products."""
        products = Product.query.filter_by(is_active=True)\
            .order_by(Product.total_sold.desc()).limit(limit).all()
        return [p.to_summary() for p in products]

    # ------------------------------------------------------------------
    # Product management (seller operations)
    # ------------------------------------------------------------------

    @staticmethod
    def create_product(seller_id, name, slug, description, price, sku,
                       category_id, inventory_count=0, image_url="",
                       compare_at_price=None, is_featured=False):
        """Create a new product listing."""
        seller = Seller.query.get(seller_id)
        if not seller:
            return None, "Seller not found"
        if not seller.is_active:
            return None, "Seller account is inactive"

        existing = Product.query.filter_by(sku=sku).first()
        if existing:
            return None, "Product with this SKU already exists"

        slug_exists = Product.query.filter_by(slug=slug).first()
        if slug_exists:
            return None, "Product with this slug already exists"

        category = Category.query.get(category_id)
        if not category:
            return None, "Category not found"

        product = Product(
            name=name,
            slug=slug,
            description=description,
            price=price,
            compare_at_price=compare_at_price,
            sku=sku,
            inventory_count=inventory_count,
            image_url=image_url,
            is_featured=is_featured,
            seller_id=seller_id,
            category_id=category_id,
        )
        db.session.add(product)
        db.session.commit()
        return product.to_dict(), None

    @staticmethod
    def update_inventory(product_id, new_count):
        """Update the inventory count for a product."""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"
        product.inventory_count = new_count
        product.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        return product.to_dict(), None

    @staticmethod
    def get_low_stock_products(seller_id=None, threshold=None):
        """Return products with inventory below threshold."""
        if threshold is None:
            threshold = config.LOW_STOCK_THRESHOLD
        q = Product.query.filter(
            Product.is_active == True,  # noqa: E712
            Product.inventory_count <= threshold,
        )
        if seller_id:
            q = q.filter_by(seller_id=seller_id)
        products = q.order_by(Product.inventory_count.asc()).all()
        return [p.to_dict() for p in products]

    # ------------------------------------------------------------------
    # Reviews
    # ------------------------------------------------------------------

    @staticmethod
    def add_review(product_id, reviewer_name, rating, title="", body="",
                   is_verified_purchase=False):
        """Add a review to a product."""
        product = Product.query.get(product_id)
        if not product:
            return None, "Product not found"

        if rating < config.MIN_REVIEW_RATING or rating > config.MAX_REVIEW_RATING:
            return None, f"Rating must be between {config.MIN_REVIEW_RATING} and {config.MAX_REVIEW_RATING}"

        review = Review(
            product_id=product_id,
            reviewer_name=reviewer_name,
            rating=rating,
            title=title,
            body=body[:config.MAX_REVIEW_LENGTH] if body else "",
            is_verified_purchase=is_verified_purchase,
        )
        db.session.add(review)

        # Recalculate product rating
        all_reviews = Review.query.filter_by(product_id=product_id).all()
        all_reviews_with_new = list(all_reviews) + [review]
        total_rating = sum(r.rating for r in all_reviews_with_new)
        product.review_count = len(all_reviews_with_new)
        product.rating = total_rating / product.review_count
        db.session.commit()
        return review.to_dict(), None

    @staticmethod
    def get_reviews(product_id, page=1, per_page=10):
        """Return paginated reviews for a product."""
        q = Review.query.filter_by(product_id=product_id)\
            .order_by(Review.created_at.desc())
        total = q.count()
        reviews = q.offset((page - 1) * per_page).limit(per_page).all()
        return {
            "reviews": [r.to_dict() for r in reviews],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }

    # ------------------------------------------------------------------
    # Seller management
    # ------------------------------------------------------------------

    @staticmethod
    def list_sellers(page=1, per_page=20, active_only=True):
        """List sellers with pagination."""
        q = Seller.query
        if active_only:
            q = q.filter_by(is_active=True)
        q = q.order_by(Seller.rating.desc())
        total = q.count()
        sellers = q.offset((page - 1) * per_page).limit(per_page).all()
        return {
            "sellers": [s.to_dict() for s in sellers],
            "total": total,
            "page": page,
            "per_page": per_page,
        }

    @staticmethod
    def get_seller(seller_id):
        """Return seller details with their products."""
        seller = Seller.query.get(seller_id)
        if not seller:
            return None
        result = seller.to_dict()
        products = seller.products.filter_by(is_active=True)\
            .order_by(Product.created_at.desc()).all()
        result["products"] = [p.to_summary() for p in products]
        return result

    @staticmethod
    def register_seller(name, store_name, email, description="", logo_url=""):
        """Register a new seller on the platform."""
        existing_email = Seller.query.filter_by(email=email).first()
        if existing_email:
            return None, "Email already registered"
        existing_store = Seller.query.filter_by(store_name=store_name).first()
        if existing_store:
            return None, "Store name already taken"

        seller = Seller(
            name=name,
            store_name=store_name,
            email=email,
            description=description,
            logo_url=logo_url,
        )
        db.session.add(seller)
        db.session.commit()
        return seller.to_dict(), None

    @staticmethod
    def update_seller(seller_id, **kwargs):
        """Update seller profile fields."""
        seller = Seller.query.get(seller_id)
        if not seller:
            return None, "Seller not found"
        allowed = {"name", "store_name", "description", "logo_url", "is_active"}
        for key, value in kwargs.items():
            if key in allowed and value is not None:
                setattr(seller, key, value)
        db.session.commit()
        return seller.to_dict(), None

    @staticmethod
    def get_seller_stats(seller_id):
        """Return sales statistics for a seller."""
        seller = Seller.query.get(seller_id)
        if not seller:
            return None

        from models.schemas import OrderItem, Order
        # Total orders containing this seller's items
        order_ids = db.session.query(OrderItem.order_id).filter_by(
            seller_id=seller_id
        ).distinct().all()
        order_id_list = [oid[0] for oid in order_ids]
        orders = Order.query.filter(Order.id.in_(order_id_list)).all() if order_id_list else []

        total_revenue = sum(
            item.line_total
            for item in OrderItem.query.filter_by(seller_id=seller_id).all()
        )
        total_units = sum(
            item.quantity
            for item in OrderItem.query.filter_by(seller_id=seller_id).all()
        )
        active_products = seller.products.filter_by(is_active=True).count()
        low_stock = seller.products.filter(
            Product.is_active == True,  # noqa: E712
            Product.inventory_count <= config.LOW_STOCK_THRESHOLD,
        ).count()

        status_counts = {}
        for order in orders:
            status_counts[order.status] = status_counts.get(order.status, 0) + 1

        return {
            "seller_id": seller_id,
            "store_name": seller.store_name,
            "total_orders": len(orders),
            "total_revenue": round(total_revenue, 2),
            "total_units_sold": total_units,
            "active_products": active_products,
            "low_stock_products": low_stock,
            "order_status_breakdown": status_counts,
            "average_rating": round(seller.rating, 2),
        }

    # ------------------------------------------------------------------
    # Platform dashboard
    # ------------------------------------------------------------------

    @staticmethod
    def get_platform_stats():
        """Return platform-wide marketplace statistics."""
        from models.schemas import Order, OrderItem

        total_products = Product.query.filter_by(is_active=True).count()
        total_sellers = Seller.query.filter_by(is_active=True).count()
        total_orders = Order.query.count()

        # Gross Merchandise Value (GMV)
        all_orders = Order.query.all()
        gmv = sum(o.total for o in all_orders)

        # Orders by status
        status_counts = {}
        for order in all_orders:
            status_counts[order.status] = status_counts.get(order.status, 0) + 1

        top_products = CatalogService.get_top_products(limit=5)
        total_reviews = Review.query.count()
        total_categories = Category.query.count()

        return {
            "total_products": total_products,
            "total_sellers": total_sellers,
            "total_orders": total_orders,
            "gmv": round(gmv, 2),
            "total_reviews": total_reviews,
            "total_categories": total_categories,
            "order_status_breakdown": status_counts,
            "top_products": top_products,
        }

    # ------------------------------------------------------------------
    # Seed helpers
    # ------------------------------------------------------------------

    @staticmethod
    def seed_categories(categories_data):
        """Bulk-insert categories from seed data."""
        for cat_data in categories_data:
            existing = Category.query.filter_by(slug=cat_data["slug"]).first()
            if not existing:
                cat = Category(
                    name=cat_data["name"],
                    slug=cat_data["slug"],
                    description=cat_data.get("description", ""),
                    icon=cat_data.get("icon", ""),
                    display_order=cat_data.get("display_order", 0),
                )
                db.session.add(cat)
        db.session.commit()

    @staticmethod
    def seed_sellers(sellers_data):
        """Bulk-insert sellers from seed data."""
        for s_data in sellers_data:
            existing = Seller.query.filter_by(email=s_data["email"]).first()
            if not existing:
                seller = Seller(
                    name=s_data["name"],
                    store_name=s_data["store_name"],
                    email=s_data["email"],
                    description=s_data.get("description", ""),
                    logo_url=s_data.get("logo_url", ""),
                    rating=s_data.get("rating", 0.0),
                    total_sales=s_data.get("total_sales", 0),
                    total_revenue=s_data.get("total_revenue", 0.0),
                )
                db.session.add(seller)
        db.session.commit()

    @staticmethod
    def seed_products(products_data):
        """Bulk-insert products from seed data."""
        for p_data in products_data:
            existing = Product.query.filter_by(sku=p_data["sku"]).first()
            if not existing:
                product = Product(
                    name=p_data["name"],
                    slug=p_data["slug"],
                    description=p_data.get("description", ""),
                    price=p_data["price"],
                    compare_at_price=p_data.get("compare_at_price"),
                    sku=p_data["sku"],
                    inventory_count=p_data.get("inventory_count", 50),
                    image_url=p_data.get("image_url", ""),
                    is_active=p_data.get("is_active", True),
                    is_featured=p_data.get("is_featured", False),
                    rating=p_data.get("rating", 0.0),
                    review_count=p_data.get("review_count", 0),
                    total_sold=p_data.get("total_sold", 0),
                    seller_id=p_data["seller_id"],
                    category_id=p_data["category_id"],
                )
                db.session.add(product)
        db.session.commit()

    @staticmethod
    def seed_reviews(reviews_data):
        """Bulk-insert reviews from seed data."""
        for r_data in reviews_data:
            review = Review(
                product_id=r_data["product_id"],
                reviewer_name=r_data["reviewer_name"],
                rating=r_data["rating"],
                title=r_data.get("title", ""),
                body=r_data.get("body", ""),
                is_verified_purchase=r_data.get("is_verified_purchase", False),
            )
            db.session.add(review)
        db.session.commit()
