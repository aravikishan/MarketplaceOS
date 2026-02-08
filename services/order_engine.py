"""Order engine -- cart management, order placement, payment simulation, fulfillment.

Handles shopping cart operations, checkout flow, payment processing
simulation, and order status lifecycle management.
"""

from __future__ import annotations

import random
import uuid
from datetime import datetime, timezone

from models.database import db
from models.schemas import CartItem, Order, OrderItem, Product, Seller
import config


class OrderEngine:
    """Service layer for cart and order operations."""

    # ------------------------------------------------------------------
    # Cart management
    # ------------------------------------------------------------------

    @staticmethod
    def get_cart(session_id):
        """Return all items in the given cart session."""
        items = CartItem.query.filter_by(session_id=session_id)\
            .order_by(CartItem.added_at.asc()).all()
        cart_items = [item.to_dict() for item in items]
        subtotal = sum(ci["line_total"] for ci in cart_items)
        return {
            "session_id": session_id,
            "items": cart_items,
            "item_count": len(cart_items),
            "subtotal": round(subtotal, 2),
        }

    @staticmethod
    def add_to_cart(session_id, product_id, quantity=1):
        """Add a product to the cart or increase quantity if already present."""
        product = Product.query.get(product_id)
        if not product or not product.is_active:
            return None, "Product not found or inactive"

        if quantity < 1:
            return None, "Quantity must be at least 1"

        if product.inventory_count < quantity:
            return None, "Insufficient inventory"

        # Check cart size limit
        current_count = CartItem.query.filter_by(session_id=session_id).count()
        if current_count >= config.MAX_CART_ITEMS:
            return None, "Cart is full"

        # Check if already in cart
        existing = CartItem.query.filter_by(
            session_id=session_id, product_id=product_id
        ).first()

        if existing:
            new_qty = existing.quantity + quantity
            if new_qty > product.inventory_count:
                return None, "Insufficient inventory for requested quantity"
            existing.quantity = new_qty
        else:
            item = CartItem(
                session_id=session_id,
                product_id=product_id,
                quantity=quantity,
            )
            db.session.add(item)

        db.session.commit()
        return OrderEngine.get_cart(session_id), None

    @staticmethod
    def update_cart_item(session_id, product_id, quantity):
        """Update the quantity of a cart item."""
        item = CartItem.query.filter_by(
            session_id=session_id, product_id=product_id
        ).first()
        if not item:
            return None, "Item not found in cart"

        if quantity < 1:
            # Remove item if quantity is 0 or less
            db.session.delete(item)
            db.session.commit()
            return OrderEngine.get_cart(session_id), None

        product = Product.query.get(product_id)
        if product and quantity > product.inventory_count:
            return None, "Insufficient inventory"

        item.quantity = quantity
        db.session.commit()
        return OrderEngine.get_cart(session_id), None

    @staticmethod
    def remove_from_cart(session_id, product_id):
        """Remove a product from the cart."""
        item = CartItem.query.filter_by(
            session_id=session_id, product_id=product_id
        ).first()
        if not item:
            return None, "Item not found in cart"

        db.session.delete(item)
        db.session.commit()
        return OrderEngine.get_cart(session_id), None

    @staticmethod
    def clear_cart(session_id):
        """Remove all items from the cart."""
        CartItem.query.filter_by(session_id=session_id).delete()
        db.session.commit()
        return {"session_id": session_id, "items": [], "item_count": 0, "subtotal": 0.0}

    # ------------------------------------------------------------------
    # Order placement
    # ------------------------------------------------------------------

    @staticmethod
    def _generate_order_number():
        """Generate a unique order number."""
        prefix = "MKT"
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:6].upper()
        return f"{prefix}-{timestamp}-{unique}"

    @staticmethod
    def place_order(session_id, customer_name, customer_email,
                    shipping_address="", payment_method="card", notes=""):
        """Convert cart into an order and simulate payment."""
        cart = OrderEngine.get_cart(session_id)
        if not cart["items"]:
            return None, "Cart is empty"

        # Validate inventory for all items
        for cart_item in cart["items"]:
            product = Product.query.get(cart_item["product_id"])
            if not product or not product.is_active:
                return None, f"Product '{cart_item.get('product', {}).get('name', 'unknown')}' is no longer available"
            if product.inventory_count < cart_item["quantity"]:
                return None, f"Insufficient inventory for '{product.name}'"

        # Calculate totals
        subtotal = cart["subtotal"]
        tax_rate = 0.08  # 8% tax
        tax = round(subtotal * tax_rate, 2)
        shipping_cost = 0.0 if subtotal >= 50.0 else 5.99
        total = round(subtotal + tax + shipping_cost, 2)

        # Create order
        order = Order(
            order_number=OrderEngine._generate_order_number(),
            session_id=session_id,
            customer_name=customer_name,
            customer_email=customer_email,
            shipping_address=shipping_address,
            status="pending",
            subtotal=subtotal,
            tax=tax,
            shipping_cost=shipping_cost,
            total=total,
            payment_method=payment_method,
            payment_status="pending",
            notes=notes,
        )
        db.session.add(order)
        db.session.flush()  # Get the order id

        # Create order items and update inventory
        for cart_item in cart["items"]:
            product = Product.query.get(cart_item["product_id"])
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                seller_id=product.seller_id,
                product_name=product.name,
                quantity=cart_item["quantity"],
                unit_price=product.price,
                line_total=round(product.price * cart_item["quantity"], 2),
            )
            db.session.add(order_item)

            # Decrease inventory
            product.inventory_count = max(0, product.inventory_count - cart_item["quantity"])
            product.total_sold += cart_item["quantity"]

            # Update seller stats
            seller = Seller.query.get(product.seller_id)
            if seller:
                seller.total_sales += cart_item["quantity"]
                seller.total_revenue += order_item.line_total

        # Clear the cart
        CartItem.query.filter_by(session_id=session_id).delete()

        # Simulate payment
        payment_result = OrderEngine._simulate_payment(order)
        if payment_result["success"]:
            order.payment_status = "paid"
            order.status = "paid"
        else:
            order.payment_status = "failed"
            order.status = "pending"

        db.session.commit()

        result = order.to_dict()
        result["payment_result"] = payment_result
        return result, None

    @staticmethod
    def _simulate_payment(order):
        """Simulate payment processing."""
        success = random.random() < config.PAYMENT_SUCCESS_RATE
        return {
            "success": success,
            "transaction_id": uuid.uuid4().hex[:12].upper() if success else None,
            "amount": order.total,
            "method": order.payment_method,
            "message": "Payment processed successfully" if success else "Payment declined -- please retry",
        }

    # ------------------------------------------------------------------
    # Order management
    # ------------------------------------------------------------------

    @staticmethod
    def get_order(order_id):
        """Return full order details."""
        order = Order.query.get(order_id)
        if not order:
            return None
        return order.to_dict()

    @staticmethod
    def get_order_by_number(order_number):
        """Return order by order number."""
        order = Order.query.filter_by(order_number=order_number).first()
        if not order:
            return None
        return order.to_dict()

    @staticmethod
    def list_orders(session_id=None, seller_id=None, status=None,
                    page=1, per_page=20):
        """List orders with optional filters."""
        q = Order.query

        if session_id:
            q = q.filter_by(session_id=session_id)
        if status:
            q = q.filter_by(status=status)

        # If seller_id is provided, only show orders containing that seller's items
        if seller_id:
            order_ids = db.session.query(OrderItem.order_id).filter_by(
                seller_id=seller_id
            ).distinct().all()
            order_id_list = [oid[0] for oid in order_ids]
            q = q.filter(Order.id.in_(order_id_list))

        q = q.order_by(Order.created_at.desc())
        total = q.count()
        orders = q.offset((page - 1) * per_page).limit(per_page).all()

        return {
            "orders": [o.to_summary() for o in orders],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        }

    @staticmethod
    def update_order_status(order_id, new_status):
        """Advance order through the fulfillment workflow."""
        order = Order.query.get(order_id)
        if not order:
            return None, "Order not found"

        valid_transitions = config.VALID_TRANSITIONS
        current = order.status
        if new_status not in valid_transitions.get(current, []):
            return None, f"Cannot transition from '{current}' to '{new_status}'"

        order.status = new_status
        order.updated_at = datetime.now(timezone.utc)

        if new_status == "cancelled":
            # Restore inventory
            for item in order.items:
                product = Product.query.get(item.product_id)
                if product:
                    product.inventory_count += item.quantity
                    product.total_sold = max(0, product.total_sold - item.quantity)
                seller = Seller.query.get(item.seller_id)
                if seller:
                    seller.total_sales = max(0, seller.total_sales - item.quantity)
                    seller.total_revenue = max(0.0, seller.total_revenue - item.line_total)

        db.session.commit()
        return order.to_dict(), None

    @staticmethod
    def retry_payment(order_id):
        """Retry payment for a pending order."""
        order = Order.query.get(order_id)
        if not order:
            return None, "Order not found"
        if order.payment_status != "failed" and order.status != "pending":
            return None, "Payment retry only available for failed/pending payments"

        payment_result = OrderEngine._simulate_payment(order)
        if payment_result["success"]:
            order.payment_status = "paid"
            order.status = "paid"
        else:
            order.payment_status = "failed"

        order.updated_at = datetime.now(timezone.utc)
        db.session.commit()

        result = order.to_dict()
        result["payment_result"] = payment_result
        return result, None

    # ------------------------------------------------------------------
    # Seed helpers
    # ------------------------------------------------------------------

    @staticmethod
    def seed_orders(orders_data):
        """Bulk-insert orders from seed data."""
        for o_data in orders_data:
            existing = Order.query.filter_by(order_number=o_data["order_number"]).first()
            if not existing:
                order = Order(
                    order_number=o_data["order_number"],
                    session_id=o_data.get("session_id", "seed-session"),
                    customer_name=o_data["customer_name"],
                    customer_email=o_data["customer_email"],
                    shipping_address=o_data.get("shipping_address", ""),
                    status=o_data.get("status", "pending"),
                    subtotal=o_data.get("subtotal", 0.0),
                    tax=o_data.get("tax", 0.0),
                    shipping_cost=o_data.get("shipping_cost", 0.0),
                    total=o_data.get("total", 0.0),
                    payment_method=o_data.get("payment_method", "card"),
                    payment_status=o_data.get("payment_status", "paid"),
                )
                db.session.add(order)
                db.session.flush()

                for item_data in o_data.get("items", []):
                    order_item = OrderItem(
                        order_id=order.id,
                        product_id=item_data["product_id"],
                        seller_id=item_data["seller_id"],
                        product_name=item_data["product_name"],
                        quantity=item_data.get("quantity", 1),
                        unit_price=item_data.get("unit_price", 0.0),
                        line_total=item_data.get("line_total", 0.0),
                    )
                    db.session.add(order_item)

        db.session.commit()
