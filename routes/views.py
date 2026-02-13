"""View routes for MarketplaceOS -- serves the SPA frontend."""

from __future__ import annotations

import os

from flask import Blueprint, send_from_directory, send_file

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
def index():
    """Serve the SPA entry point."""
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
    return send_file(os.path.join(frontend_dir, "index.html"))


@views_bp.route("/static/css/<path:filename>")
def serve_css(filename):
    """Serve CSS files."""
    static_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "frontend", "static", "css"
    )
    return send_from_directory(static_dir, filename)


@views_bp.route("/static/js/<path:filename>")
def serve_js(filename):
    """Serve JavaScript files."""
    static_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "frontend", "static", "js"
    )
    return send_from_directory(static_dir, filename)
