"""SQLite database setup and initialization for MarketplaceOS."""

import os

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """Initialize the database with the Flask app."""
    instance_dir = os.path.join(app.root_path, "instance")
    os.makedirs(instance_dir, exist_ok=True)

    db.init_app(app)

    with app.app_context():
        from models.schemas import (  # noqa: F401
            Seller, Product, Category, Order, OrderItem, Review, CartItem,
        )
        db.create_all()

    return db
