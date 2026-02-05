"""SQLAlchemy models for MarketplaceOS.

Models: Seller, Category, Product, Review, CartItem, Order, OrderItem
"""

from datetime import datetime, timezone

from models.database import db


def _utcnow():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


class Seller(db.Model):
    """A marketplace seller / store."""

    __tablename__ = "sellers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    store_name = db.Column(db.String(200), unique=True, nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True, default="")
    logo_url = db.Column(db.String(500), nullable=True, default="")
    rating = db.Column(db.Float, nullable=False, default=0.0)
    total_sales = db.Column(db.Integer, nullable=False, default=0)
    total_revenue = db.Column(db.Float, nullable=False, default=0.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    joined_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    products = db.relationship("Product", backref="seller", lazy="dynamic")

    def to_dict(self):
        """Serialize seller to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "store_name": self.store_name,
            "email": self.email,
            "description": self.description or "",
            "logo_url": self.logo_url or "",
            "rating": round(self.rating, 2),
            "total_sales": self.total_sales,
            "total_revenue": round(self.total_revenue, 2),
            "is_active": self.is_active,
            "joined_at": self.joined_at.isoformat() if self.joined_at else None,
            "product_count": self.products.count(),
        }


class Category(db.Model):
    """Product category for organizing the catalog."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True, default="")
    icon = db.Column(db.String(50), nullable=True, default="")
    parent_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)
    display_order = db.Column(db.Integer, nullable=False, default=0)

    products = db.relationship("Product", backref="category", lazy="dynamic")
    children = db.relationship("Category", backref=db.backref("parent", remote_side=[id]))

    def to_dict(self):
        """Serialize category to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description or "",
            "icon": self.icon or "",
            "parent_id": self.parent_id,
            "display_order": self.display_order,
            "product_count": self.products.count(),
        }


class Product(db.Model):
    """A product listed on the marketplace."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(250), nullable=False)
    slug = db.Column(db.String(280), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True, default="")
    price = db.Column(db.Float, nullable=False, default=0.0)
    compare_at_price = db.Column(db.Float, nullable=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    inventory_count = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.String(500), nullable=True, default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    rating = db.Column(db.Float, nullable=False, default=0.0)
    review_count = db.Column(db.Integer, nullable=False, default=0)
    total_sold = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    seller_id = db.Column(db.Integer, db.ForeignKey("sellers.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)

    reviews = db.relationship("Review", backref="product", lazy="dynamic")
    order_items = db.relationship("OrderItem", backref="product", lazy="dynamic")

    def to_dict(self):
        """Serialize product to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description or "",
            "price": round(self.price, 2),
            "compare_at_price": round(self.compare_at_price, 2) if self.compare_at_price else None,
            "sku": self.sku,
            "inventory_count": self.inventory_count,
            "image_url": self.image_url or "",
            "is_active": self.is_active,
            "is_featured": self.is_featured,
            "rating": round(self.rating, 2),
            "review_count": self.review_count,
            "total_sold": self.total_sold,
            "seller_id": self.seller_id,
            "category_id": self.category_id,
            "seller_name": self.seller.store_name if self.seller else None,
            "category_name": self.category.name if self.category else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def to_summary(self):
        """Compact product summary for listing views."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "price": round(self.price, 2),
            "compare_at_price": round(self.compare_at_price, 2) if self.compare_at_price else None,
            "image_url": self.image_url or "",
            "rating": round(self.rating, 2),
            "review_count": self.review_count,
            "seller_name": self.seller.store_name if self.seller else None,
            "is_featured": self.is_featured,
            "inventory_count": self.inventory_count,
        }


class Review(db.Model):
    """A product review with star rating."""

    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    reviewer_name = db.Column(db.String(120), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=True, default="")
    body = db.Column(db.Text, nullable=True, default="")
    is_verified_purchase = db.Column(db.Boolean, nullable=False, default=False)
    helpful_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        """Serialize review to dictionary."""
        return {
            "id": self.id,
            "product_id": self.product_id,
            "reviewer_name": self.reviewer_name,
            "rating": self.rating,
            "title": self.title or "",
            "body": self.body or "",
            "is_verified_purchase": self.is_verified_purchase,
            "helpful_count": self.helpful_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CartItem(db.Model):
    """An item in a shopping cart, keyed by session_id."""

    __tablename__ = "cart_items"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    added_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    product = db.relationship("Product", backref="cart_items_rel")

    def to_dict(self):
        """Serialize cart item to dictionary."""
        product_data = self.product.to_summary() if self.product else {}
        return {
            "id": self.id,
            "session_id": self.session_id,
            "product_id": self.product_id,
            "quantity": self.quantity,
            "line_total": round(self.quantity * (self.product.price if self.product else 0), 2),
            "product": product_data,
            "added_at": self.added_at.isoformat() if self.added_at else None,
        }


class Order(db.Model):
    """A marketplace order containing one or more items."""

    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(30), unique=True, nullable=False)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    customer_name = db.Column(db.String(150), nullable=False)
    customer_email = db.Column(db.String(200), nullable=False)
    shipping_address = db.Column(db.Text, nullable=True, default="")
    status = db.Column(db.String(30), nullable=False, default="pending")
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    tax = db.Column(db.Float, nullable=False, default=0.0)
    shipping_cost = db.Column(db.Float, nullable=False, default=0.0)
    total = db.Column(db.Float, nullable=False, default=0.0)
    payment_method = db.Column(db.String(50), nullable=True, default="card")
    payment_status = db.Column(db.String(30), nullable=False, default="pending")
    notes = db.Column(db.Text, nullable=True, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    items = db.relationship("OrderItem", backref="order", lazy="dynamic")

    def to_dict(self):
        """Serialize order to dictionary."""
        return {
            "id": self.id,
            "order_number": self.order_number,
            "session_id": self.session_id,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "shipping_address": self.shipping_address or "",
            "status": self.status,
            "subtotal": round(self.subtotal, 2),
            "tax": round(self.tax, 2),
            "shipping_cost": round(self.shipping_cost, 2),
            "total": round(self.total, 2),
            "payment_method": self.payment_method or "card",
            "payment_status": self.payment_status,
            "notes": self.notes or "",
            "items": [item.to_dict() for item in self.items],
            "item_count": self.items.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def to_summary(self):
        """Compact order summary for listing views."""
        return {
            "id": self.id,
            "order_number": self.order_number,
            "customer_name": self.customer_name,
            "status": self.status,
            "total": round(self.total, 2),
            "item_count": self.items.count(),
            "payment_status": self.payment_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class OrderItem(db.Model):
    """A single line item within an order."""

    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey("sellers.id"), nullable=False)
    product_name = db.Column(db.String(250), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    line_total = db.Column(db.Float, nullable=False, default=0.0)

    seller = db.relationship("Seller", backref="order_items")

    def to_dict(self):
        """Serialize order item to dictionary."""
        return {
            "id": self.id,
            "order_id": self.order_id,
            "product_id": self.product_id,
            "seller_id": self.seller_id,
            "product_name": self.product_name,
            "quantity": self.quantity,
            "unit_price": round(self.unit_price, 2),
            "line_total": round(self.line_total, 2),
        }
