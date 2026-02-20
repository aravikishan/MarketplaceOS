/* =========================================================
   MarketplaceOS -- SPA Frontend
   Product browsing, cart, checkout, seller dashboard
   ========================================================= */

(function () {
    "use strict";

    /* ---- State ---- */
    const state = {
        sessionId: localStorage.getItem("mkt_session") || generateSessionId(),
        cart: { items: [], item_count: 0, subtotal: 0 },
        categories: [],
        currentRoute: "",
    };
    localStorage.setItem("mkt_session", state.sessionId);

    function generateSessionId() {
        return "sess_" + Date.now().toString(36) + Math.random().toString(36).substr(2, 8);
    }

    /* ---- API helpers ---- */
    async function api(path, options = {}) {
        const url = "/api" + path;
        const opts = { headers: { "Content-Type": "application/json" }, ...options };
        try {
            const resp = await fetch(url, opts);
            const data = await resp.json();
            if (!resp.ok) throw new Error(data.error || "Request failed");
            return data;
        } catch (err) {
            console.error("API error:", err);
            throw err;
        }
    }

    /* ---- Toast notifications ---- */
    function showToast(message, type = "success") {
        let container = document.querySelector(".toast-container");
        if (!container) {
            container = document.createElement("div");
            container.className = "toast-container";
            document.body.appendChild(container);
        }
        const toast = document.createElement("div");
        toast.className = "toast toast-" + type;
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => { toast.remove(); }, 3500);
    }

    /* ---- Star rendering ---- */
    function renderStars(rating, count) {
        const full = Math.floor(rating);
        const half = rating - full >= 0.5 ? 1 : 0;
        const empty = 5 - full - half;
        let stars = "";
        for (let i = 0; i < full; i++) stars += "&#9733;";
        for (let i = 0; i < half; i++) stars += "&#9734;";
        for (let i = 0; i < empty; i++) stars += "&#9734;";
        const countStr = count !== undefined ? ' <span class="count">(' + count + ")</span>" : "";
        return '<span class="product-rating">' + stars + countStr + "</span>";
    }

    function formatPrice(p) { return "$" + Number(p).toFixed(2); }

    /* ---- Cart ---- */
    async function loadCart() {
        try {
            state.cart = await api("/cart/" + state.sessionId);
        } catch (e) {
            state.cart = { items: [], item_count: 0, subtotal: 0 };
        }
        updateCartUI();
    }

    function updateCartUI() {
        const badge = document.getElementById("cartBadge");
        if (badge) badge.textContent = state.cart.item_count || 0;

        const container = document.getElementById("cartItems");
        const footer = document.getElementById("cartFooter");
        if (!container) return;

        if (!state.cart.items || state.cart.items.length === 0) {
            container.innerHTML = '<p class="cart-empty">Your cart is empty</p>';
            if (footer) footer.style.display = "none";
            return;
        }

        if (footer) footer.style.display = "block";
        const totalEl = document.getElementById("cartTotal");
        if (totalEl) totalEl.textContent = formatPrice(state.cart.subtotal);

        container.innerHTML = state.cart.items.map(function (item) {
            return '<div class="cart-item">' +
                '<div class="cart-item-img">&#128230;</div>' +
                '<div class="cart-item-info">' +
                '<div class="cart-item-name">' + escapeHtml(item.product.name || "") + "</div>" +
                '<div class="cart-item-price">' + formatPrice(item.product.price || 0) + "</div>" +
                '<div class="cart-item-qty">' +
                '<button class="qty-btn" onclick="window.mkt.updateQty(' + item.product_id + "," + (item.quantity - 1) + ')">-</button>' +
                "<span>" + item.quantity + "</span>" +
                '<button class="qty-btn" onclick="window.mkt.updateQty(' + item.product_id + "," + (item.quantity + 1) + ')">+</button>' +
                "</div></div>" +
                '<button class="cart-item-remove" onclick="window.mkt.removeFromCart(' + item.product_id + ')">&times;</button>' +
                "</div>";
        }).join("");
    }

    async function addToCart(productId, qty) {
        try {
            state.cart = await api("/cart/" + state.sessionId + "/add", {
                method: "POST",
                body: JSON.stringify({ product_id: productId, quantity: qty || 1 }),
            });
            updateCartUI();
            showToast("Added to cart!");
        } catch (e) {
            showToast(e.message, "error");
        }
    }

    async function updateQty(productId, qty) {
        try {
            if (qty < 1) {
                state.cart = await api("/cart/" + state.sessionId + "/remove", {
                    method: "DELETE",
                    body: JSON.stringify({ product_id: productId }),
                });
            } else {
                state.cart = await api("/cart/" + state.sessionId + "/update", {
                    method: "PUT",
                    body: JSON.stringify({ product_id: productId, quantity: qty }),
                });
            }
            updateCartUI();
        } catch (e) { showToast(e.message, "error"); }
    }

    async function removeFromCart(productId) {
        try {
            state.cart = await api("/cart/" + state.sessionId + "/remove", {
                method: "DELETE",
                body: JSON.stringify({ product_id: productId }),
            });
            updateCartUI();
            showToast("Removed from cart");
        } catch (e) { showToast(e.message, "error"); }
    }

    async function clearCart() {
        try {
            state.cart = await api("/cart/" + state.sessionId + "/clear", { method: "DELETE" });
            updateCartUI();
            showToast("Cart cleared");
        } catch (e) { showToast(e.message, "error"); }
    }

    /* ---- Cart sidebar toggle ---- */
    function toggleCart(open) {
        var sidebar = document.getElementById("cartSidebar");
        var overlay = document.getElementById("cartOverlay");
        if (sidebar) sidebar.classList.toggle("open", open);
        if (overlay) overlay.classList.toggle("open", open);
    }

    /* ---- HTML helpers ---- */
    function escapeHtml(str) {
        var d = document.createElement("div");
        d.textContent = str;
        return d.innerHTML;
    }

    function productCardHtml(p) {
        var badge = p.is_featured ? '<span class="product-badge">Featured</span>' : "";
        var comparePrice = p.compare_at_price
            ? '<span class="product-compare-price">' + formatPrice(p.compare_at_price) + "</span>"
            : "";
        return '<div class="product-card" onclick="window.mkt.navigate('#/product/' + p.id + '')">' +
            '<div class="product-img">' + badge + "&#128230;</div>" +
            '<div class="product-info">' +
            '<div class="product-name">' + escapeHtml(p.name) + "</div>" +
            '<div class="product-seller">' + escapeHtml(p.seller_name || "") + "</div>" +
            '<div class="product-price-row">' +
            '<span class="product-price">' + formatPrice(p.price) + "</span>" +
            comparePrice + "</div>" +
            renderStars(p.rating || 0, p.review_count) +
            "</div>" +
            '<div class="product-actions">' +
            '<button class="btn btn-primary btn-sm btn-block" onclick="event.stopPropagation();window.mkt.addToCart(' + p.id + ',1)">Add to Cart</button>' +
            "</div></div>";
    }

    function sellerCardHtml(s) {
        var initial = (s.store_name || "S").charAt(0).toUpperCase();
        return '<div class="seller-card" onclick="window.mkt.navigate('#/seller/' + s.id + '')">' +
            '<div class="seller-header">' +
            '<div class="seller-avatar">' + initial + "</div>" +
            "<div>" +
            '<div class="seller-name">' + escapeHtml(s.store_name) + "</div>" +
            '<div class="seller-meta">' + escapeHtml(s.name) + "</div>" +
            "</div></div>" +
            '<div class="seller-stats">' +
            '<div><div class="seller-stat-value">' + (s.product_count || 0) + '</div><div class="seller-stat-label">Products</div></div>' +
            '<div><div class="seller-stat-value">' + renderStars(s.rating || 0) + '</div><div class="seller-stat-label">Rating</div></div>' +
            '<div><div class="seller-stat-value">' + (s.total_sales || 0) + '</div><div class="seller-stat-label">Sales</div></div>' +
            "</div></div>";
    }

    function orderCardHtml(o) {
        return '<div class="order-card">' +
            '<div class="order-header">' +
            '<span class="order-number">' + escapeHtml(o.order_number) + "</span>" +
            '<span class="order-status status-' + o.status + '">' + o.status + "</span>" +
            "</div>" +
            '<div class="order-meta">' +
            "<span>Customer: " + escapeHtml(o.customer_name) + "</span>" +
            "<span>Items: " + o.item_count + "</span>" +
            "<span>Total: " + formatPrice(o.total) + "</span>" +
            "<span>" + new Date(o.created_at).toLocaleDateString() + "</span>" +
            "</div></div>";
    }

    function paginationHtml(data, baseHash) {
        if (!data.pages || data.pages <= 1) return "";
        var html = '<div class="pagination">';
        for (var i = 1; i <= data.pages; i++) {
            var active = i === data.page ? " active" : "";
            html += '<button class="page-btn' + active + '" onclick="window.mkt.navigate('' + baseHash + "?page=" + i + "')">" + i + "</button>";
        }
        return html + "</div>";
    }

    /* ---- Router ---- */
    function getRouteParams() {
        var hash = window.location.hash || "#/";
        var qIndex = hash.indexOf("?");
        var path = qIndex >= 0 ? hash.substring(0, qIndex) : hash;
        var params = {};
        if (qIndex >= 0) {
            var qs = hash.substring(qIndex + 1);
            qs.split("&").forEach(function (pair) {
                var kv = pair.split("=");
                if (kv.length === 2) params[decodeURIComponent(kv[0])] = decodeURIComponent(kv[1]);
            });
        }
        return { path: path, params: params };
    }

    async function router() {
        var rp = getRouteParams();
        var path = rp.path;
        var params = rp.params;
        state.currentRoute = path;

        // Update nav active state
        document.querySelectorAll(".nav-link").forEach(function (el) {
            el.classList.remove("active");
        });

        var app = document.getElementById("app");
        if (!app) return;
        app.innerHTML = '<div class="loading-spinner">Loading...</div>';

        try {
            if (path === "#/" || path === "#") {
                setNavActive("home");
                await renderHome(app);
            } else if (path === "#/products") {
                setNavActive("products");
                await renderProducts(app, params);
            } else if (path.match(/^#\/product\/\d+$/)) {
                setNavActive("products");
                var prodId = path.split("/").pop();
                await renderProductDetail(app, prodId);
            } else if (path === "#/cart") {
                await renderCheckout(app);
            } else if (path === "#/orders") {
                setNavActive("orders");
                await renderOrders(app, params);
            } else if (path === "#/sellers") {
                setNavActive("sellers");
                await renderSellers(app, params);
            } else if (path.match(/^#\/seller\/\d+$/)) {
                setNavActive("sellers");
                var sellerId = path.split("/").pop();
                await renderSellerDetail(app, sellerId);
            } else {
                app.innerHTML = '<div class="empty-state"><h3>Page Not Found</h3><p>The page you are looking for does not exist.</p></div>';
            }
        } catch (e) {
            app.innerHTML = '<div class="empty-state"><h3>Error</h3><p>' + escapeHtml(e.message) + "</p></div>";
        }
    }

    function setNavActive(route) {
        document.querySelectorAll(".nav-link").forEach(function (el) {
            if (el.dataset.route === route) el.classList.add("active");
        });
    }

    function navigate(hash) {
        window.location.hash = hash;
    }

    /* ---- Page Renderers ---- */

    async function renderHome(app) {
        var stats = await api("/dashboard/stats");
        var featured = await api("/products/featured?limit=8");
        var cats = await api("/categories");
        state.categories = cats.categories || [];

        var html = '<div class="hero">' +
            "<h1>Welcome to MarketplaceOS</h1>" +
            "<p>Your one-stop marketplace platform. Browse thousands of products from verified sellers.</p>" +
            '<a href="#/products" class="btn btn-secondary">Browse Products</a>' +
            "</div>";

        html += '<div class="stats-grid">' +
            '<div class="stat-card"><div class="stat-value">' + stats.total_products + '</div><div class="stat-label">Products</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + stats.total_sellers + '</div><div class="stat-label">Sellers</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + stats.total_orders + '</div><div class="stat-label">Orders</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + formatPrice(stats.gmv) + '</div><div class="stat-label">GMV</div></div>' +
            "</div>";

        if (state.categories.length > 0) {
            html += '<h2 class="section-title">Categories</h2>';
            html += '<div class="category-pills">';
            state.categories.forEach(function (c) {
                html += '<span class="category-pill" onclick="window.mkt.navigate('#/products?category_id=' + c.id + '')">' +
                    (c.icon ? c.icon + " " : "") + escapeHtml(c.name) + "</span>";
            });
            html += "</div>";
        }

        if (featured.products && featured.products.length > 0) {
            html += '<h2 class="section-title">Featured Products</h2>';
            html += '<div class="product-grid">';
            featured.products.forEach(function (p) { html += productCardHtml(p); });
            html += "</div>";
        }

        app.innerHTML = html;
    }

    async function renderProducts(app, params) {
        var page = parseInt(params.page) || 1;
        var categoryId = params.category_id || "";
        var q = params.q || "";
        var sortBy = params.sort_by || "created_at";
        var minPrice = params.min_price || "";
        var maxPrice = params.max_price || "";

        // Load categories for filter
        if (state.categories.length === 0) {
            var catData = await api("/categories");
            state.categories = catData.categories || [];
        }

        var data;
        if (q) {
            data = await api("/products/search?q=" + encodeURIComponent(q) +
                "&page=" + page +
                (categoryId ? "&category_id=" + categoryId : "") +
                (minPrice ? "&min_price=" + minPrice : "") +
                (maxPrice ? "&max_price=" + maxPrice : "") +
                "&sort_by=" + sortBy);
        } else {
            data = await api("/products?page=" + page +
                (categoryId ? "&category_id=" + categoryId : "") +
                "&sort_by=" + sortBy + "&sort_order=desc");
        }

        var html = "<h1>Products</h1>";

        // Category pills
        html += '<div class="category-pills">' +
            '<span class="category-pill' + (!categoryId ? " active" : "") + '" onclick="window.mkt.navigate('#/products')">All</span>';
        state.categories.forEach(function (c) {
            var active = String(c.id) === String(categoryId) ? " active" : "";
            html += '<span class="category-pill' + active + '" onclick="window.mkt.navigate('#/products?category_id=' + c.id + '')">' +
                escapeHtml(c.name) + "</span>";
        });
        html += "</div>";

        // Filters bar
        html += '<div class="filters-bar">' +
            '<div class="filter-group"><label>Sort:</label>' +
            '<select class="filter-select" onchange="window.mkt.applySort(this.value)">' +
            '<option value="created_at"' + (sortBy === "created_at" ? " selected" : "") + '>Newest</option>' +
            '<option value="price_asc"' + (sortBy === "price_asc" ? " selected" : "") + '>Price: Low to High</option>' +
            '<option value="price_desc"' + (sortBy === "price_desc" ? " selected" : "") + '>Price: High to Low</option>' +
            '<option value="rating"' + (sortBy === "rating" ? " selected" : "") + '>Rating</option>' +
            '<option value="best_selling"' + (sortBy === "best_selling" ? " selected" : "") + '>Best Selling</option>' +
            "</select></div>" +
            '<div class="filter-group"><label>Min $:</label>' +
            '<input type="number" class="filter-input" id="filterMinPrice" value="' + escapeHtml(minPrice) + '" placeholder="0"></div>' +
            '<div class="filter-group"><label>Max $:</label>' +
            '<input type="number" class="filter-input" id="filterMaxPrice" value="' + escapeHtml(maxPrice) + '" placeholder="999"></div>' +
            '<button class="btn btn-sm btn-primary" onclick="window.mkt.applyPriceFilter()">Filter</button>' +
            '<span style="color:var(--text-muted);font-size:0.85rem;">' + data.total + " products found</span>" +
            "</div>";

        if (data.products && data.products.length > 0) {
            html += '<div class="product-grid">';
            data.products.forEach(function (p) { html += productCardHtml(p); });
            html += "</div>";
            html += paginationHtml(data, "#/products" + (categoryId ? "?category_id=" + categoryId : ""));
        } else {
            html += '<div class="empty-state"><h3>No products found</h3><p>Try adjusting your filters or search query.</p></div>';
        }

        app.innerHTML = html;
    }

    async function renderProductDetail(app, productId) {
        var product = await api("/products/" + productId);

        var comparePrice = product.compare_at_price
            ? '<span class="product-compare-price" style="font-size:1.1rem;margin-left:0.75rem;">' + formatPrice(product.compare_at_price) + "</span>"
            : "";

        var stockLabel = product.inventory_count > 0
            ? '<span style="color:var(--accent);">In Stock (' + product.inventory_count + " available)</span>"
            : '<span style="color:var(--danger);">Out of Stock</span>';

        var html = '<div class="product-detail">' +
            '<div class="product-detail-img">&#128230;</div>' +
            '<div class="product-detail-info">' +
            "<h1>" + escapeHtml(product.name) + "</h1>" +
            '<div class="product-detail-price">' + formatPrice(product.price) + comparePrice + "</div>" +
            renderStars(product.rating || 0, product.review_count) +
            '<div class="product-detail-meta">' +
            "<span>Seller: <a href=\"#/seller/" + product.seller_id + "\">" + escapeHtml(product.seller_name || "") + "</a></span>" +
            "<span>Category: " + escapeHtml(product.category_name || "") + "</span>" +
            "<span>SKU: " + escapeHtml(product.sku) + "</span>" +
            "<span>" + stockLabel + "</span>" +
            "</div>" +
            '<div class="add-to-cart-section">' +
            '<input type="number" class="qty-input" id="addQty" value="1" min="1" max="' + product.inventory_count + '">' +
            '<button class="btn btn-primary" onclick="window.mkt.addToCart(' + product.id + ',parseInt(document.getElementById('addQty').value))"' +
            (product.inventory_count <= 0 ? " disabled" : "") + ">Add to Cart</button>" +
            "</div>" +
            "<p>" + escapeHtml(product.description || "") + "</p>" +
            "</div></div>";

        // Reviews section
        html += '<div class="reviews-section"><div class="card">' +
            '<div class="card-header">Reviews (' + (product.review_count || 0) + ")</div>" +
            '<div class="card-body">';

        if (product.reviews && product.reviews.length > 0) {
            product.reviews.forEach(function (r) {
                var verified = r.is_verified_purchase ? '<span class="verified-badge">Verified</span>' : "";
                html += '<div class="review-card">' +
                    '<div class="review-header">' +
                    '<span class="review-author">' + escapeHtml(r.reviewer_name) + verified + "</span>" +
                    '<span class="review-date">' + new Date(r.created_at).toLocaleDateString() + "</span>" +
                    "</div>" +
                    '<div class="review-stars">' + renderStars(r.rating) + "</div>" +
                    (r.title ? '<div class="review-title">' + escapeHtml(r.title) + "</div>" : "") +
                    '<div class="review-body">' + escapeHtml(r.body || "") + "</div>" +
                    "</div>";
            });
        } else {
            html += '<p class="cart-empty">No reviews yet.</p>';
        }

        // Review form
        html += '<div style="margin-top:1.5rem;padding-top:1rem;border-top:1px solid var(--border);">' +
            "<h4>Write a Review</h4>" +
            '<div class="form-group"><label>Your Name</label><input type="text" class="form-control" id="revName"></div>' +
            '<div class="form-group"><label>Rating</label>' +
            '<div class="star-rating" id="starRating">' +
            '<span class="star" data-v="1">&#9733;</span><span class="star" data-v="2">&#9733;</span>' +
            '<span class="star" data-v="3">&#9733;</span><span class="star" data-v="4">&#9733;</span>' +
            '<span class="star" data-v="5">&#9733;</span></div>' +
            '<input type="hidden" id="revRating" value="5"></div>' +
            '<div class="form-group"><label>Title</label><input type="text" class="form-control" id="revTitle"></div>' +
            '<div class="form-group"><label>Review</label><textarea class="form-control" id="revBody" rows="3"></textarea></div>' +
            '<button class="btn btn-primary" onclick="window.mkt.submitReview(' + product.id + ')">Submit Review</button>' +
            "</div>";

        html += "</div></div></div>";
        app.innerHTML = html;

        // Set up star rating interaction
        setupStarRating();
    }

    function setupStarRating() {
        var container = document.getElementById("starRating");
        if (!container) return;
        var stars = container.querySelectorAll(".star");
        var input = document.getElementById("revRating");
        var currentVal = 5;
        highlightStars(stars, currentVal);

        stars.forEach(function (s) {
            s.addEventListener("click", function () {
                currentVal = parseInt(s.dataset.v);
                if (input) input.value = currentVal;
                highlightStars(stars, currentVal);
            });
            s.addEventListener("mouseenter", function () {
                highlightStars(stars, parseInt(s.dataset.v));
            });
        });
        container.addEventListener("mouseleave", function () {
            highlightStars(stars, currentVal);
        });
    }

    function highlightStars(stars, val) {
        stars.forEach(function (s) {
            s.classList.toggle("filled", parseInt(s.dataset.v) <= val);
        });
    }

    async function submitReview(productId) {
        var name = (document.getElementById("revName") || {}).value || "";
        var rating = parseInt((document.getElementById("revRating") || {}).value) || 5;
        var title = (document.getElementById("revTitle") || {}).value || "";
        var body = (document.getElementById("revBody") || {}).value || "";

        if (!name.trim()) { showToast("Please enter your name", "error"); return; }

        try {
            await api("/products/" + productId + "/reviews", {
                method: "POST",
                body: JSON.stringify({
                    reviewer_name: name.trim(),
                    rating: rating,
                    title: title.trim(),
                    body: body.trim(),
                }),
            });
            showToast("Review submitted!");
            router(); // Refresh
        } catch (e) {
            showToast(e.message, "error");
        }
    }

    async function renderCheckout(app) {
        await loadCart();
        if (state.cart.items.length === 0) {
            app.innerHTML = '<div class="empty-state"><h3>Your Cart is Empty</h3>' +
                '<p>Add some products before checking out.</p>' +
                '<a href="#/products" class="btn btn-primary" style="margin-top:1rem;">Browse Products</a></div>';
            return;
        }

        var html = "<h1>Checkout</h1>" +
            '<div style="display:grid;grid-template-columns:1fr 1fr;gap:2rem;">' +
            '<div class="card"><div class="card-header">Cart Summary (' + state.cart.item_count + " items)</div>" +
            '<div class="card-body">';

        state.cart.items.forEach(function (item) {
            html += '<div style="display:flex;justify-content:space-between;padding:0.75rem 0;border-bottom:1px solid var(--border-light);">' +
                "<div><strong>" + escapeHtml(item.product.name || "") + "</strong><br>" +
                '<span style="font-size:0.85rem;color:var(--text-light);">Qty: ' + item.quantity +
                " x " + formatPrice(item.product.price || 0) + "</span></div>" +
                '<div style="font-weight:600;">' + formatPrice(item.line_total) + "</div></div>";
        });

        var tax = (state.cart.subtotal * 0.08).toFixed(2);
        var shipping = state.cart.subtotal >= 50 ? 0 : 5.99;
        var total = (state.cart.subtotal + parseFloat(tax) + shipping).toFixed(2);

        html += '<div style="margin-top:1rem;padding-top:0.75rem;border-top:2px solid var(--border);">' +
            '<div style="display:flex;justify-content:space-between;margin-bottom:0.375rem;"><span>Subtotal</span><span>' + formatPrice(state.cart.subtotal) + "</span></div>" +
            '<div style="display:flex;justify-content:space-between;margin-bottom:0.375rem;"><span>Tax (8%)</span><span>' + formatPrice(tax) + "</span></div>" +
            '<div style="display:flex;justify-content:space-between;margin-bottom:0.375rem;"><span>Shipping</span><span>' + (shipping > 0 ? formatPrice(shipping) : "Free") + "</span></div>" +
            '<div style="display:flex;justify-content:space-between;font-weight:700;font-size:1.1rem;margin-top:0.5rem;"><span>Total</span><span>' + formatPrice(total) + "</span></div>" +
            "</div></div></div>";

        html += '<div class="checkout-form"><div class="card"><div class="card-header">Shipping & Payment</div><div class="card-body">' +
            '<div class="form-group"><label>Full Name *</label><input type="text" class="form-control" id="coName"></div>' +
            '<div class="form-group"><label>Email *</label><input type="email" class="form-control" id="coEmail"></div>' +
            '<div class="form-group"><label>Shipping Address</label><textarea class="form-control" id="coAddress" rows="2"></textarea></div>' +
            '<div class="form-group"><label>Payment Method</label>' +
            '<select class="form-control" id="coPayment"><option value="card">Credit Card</option><option value="paypal">PayPal</option><option value="bank">Bank Transfer</option></select></div>' +
            '<div class="form-group"><label>Order Notes</label><textarea class="form-control" id="coNotes" rows="2" placeholder="Optional notes"></textarea></div>' +
            '<button class="btn btn-primary btn-block" onclick="window.mkt.placeOrder()">Place Order</button>' +
            "</div></div></div></div>";

        app.innerHTML = html;
    }

    async function placeOrder() {
        var name = (document.getElementById("coName") || {}).value || "";
        var email = (document.getElementById("coEmail") || {}).value || "";
        var address = (document.getElementById("coAddress") || {}).value || "";
        var payment = (document.getElementById("coPayment") || {}).value || "card";
        var notes = (document.getElementById("coNotes") || {}).value || "";

        if (!name.trim() || !email.trim()) {
            showToast("Name and email are required", "error");
            return;
        }

        try {
            var order = await api("/orders", {
                method: "POST",
                body: JSON.stringify({
                    session_id: state.sessionId,
                    customer_name: name.trim(),
                    customer_email: email.trim(),
                    shipping_address: address.trim(),
                    payment_method: payment,
                    notes: notes.trim(),
                }),
            });
            state.cart = { items: [], item_count: 0, subtotal: 0 };
            updateCartUI();
            showToast("Order placed: " + order.order_number);
            navigate("#/orders");
        } catch (e) {
            showToast(e.message, "error");
        }
    }

    async function renderOrders(app, params) {
        var page = parseInt(params.page) || 1;
        var data = await api("/orders?session_id=" + state.sessionId + "&page=" + page);

        var html = "<h1>My Orders</h1>";

        if (data.orders && data.orders.length > 0) {
            html += '<div class="order-list">';
            data.orders.forEach(function (o) { html += orderCardHtml(o); });
            html += "</div>";
            html += paginationHtml(data, "#/orders");
        } else {
            html += '<div class="empty-state"><h3>No Orders Yet</h3>' +
                '<p>Your order history will appear here after you place an order.</p>' +
                '<a href="#/products" class="btn btn-primary" style="margin-top:1rem;">Browse Products</a></div>';
        }

        app.innerHTML = html;
    }

    async function renderSellers(app, params) {
        var page = parseInt(params.page) || 1;
        var data = await api("/sellers?page=" + page);

        var html = "<h1>Sellers</h1>";

        if (data.sellers && data.sellers.length > 0) {
            html += '<div class="seller-grid">';
            data.sellers.forEach(function (s) { html += sellerCardHtml(s); });
            html += "</div>";
            html += paginationHtml(data, "#/sellers");
        } else {
            html += '<div class="empty-state"><h3>No Sellers</h3><p>No sellers registered yet.</p></div>';
        }

        app.innerHTML = html;
    }

    async function renderSellerDetail(app, sellerId) {
        var seller = await api("/sellers/" + sellerId);
        var stats = await api("/sellers/" + sellerId + "/stats");

        var initial = (seller.store_name || "S").charAt(0).toUpperCase();
        var html = '<div style="display:flex;align-items:center;gap:1.5rem;margin-bottom:2rem;">' +
            '<div class="seller-avatar" style="width:70px;height:70px;font-size:1.75rem;">' + initial + "</div>" +
            "<div><h1 style=\"margin-bottom:0.25rem;\">" + escapeHtml(seller.store_name) + "</h1>" +
            '<p style="color:var(--text-light);">' + escapeHtml(seller.description || "") + "</p>" +
            renderStars(seller.rating || 0) +
            "</div></div>";

        html += '<div class="stats-grid">' +
            '<div class="stat-card"><div class="stat-value">' + stats.active_products + '</div><div class="stat-label">Products</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + stats.total_orders + '</div><div class="stat-label">Orders</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + formatPrice(stats.total_revenue) + '</div><div class="stat-label">Revenue</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + stats.total_units_sold + '</div><div class="stat-label">Units Sold</div></div>' +
            '<div class="stat-card"><div class="stat-value">' + stats.low_stock_products + '</div><div class="stat-label">Low Stock</div></div>' +
            "</div>";

        if (seller.products && seller.products.length > 0) {
            html += '<h2 class="section-title">Products</h2>';
            html += '<div class="product-grid">';
            seller.products.forEach(function (p) { html += productCardHtml(p); });
            html += "</div>";
        }

        app.innerHTML = html;
    }

    /* ---- Sort / Filter helpers ---- */
    function applySort(val) {
        var rp = getRouteParams();
        var params = rp.params;
        params.sort_by = val;
        params.page = "1";
        var qs = Object.keys(params).map(function (k) { return k + "=" + encodeURIComponent(params[k]); }).join("&");
        navigate("#/products?" + qs);
    }

    function applyPriceFilter() {
        var rp = getRouteParams();
        var params = rp.params;
        var minEl = document.getElementById("filterMinPrice");
        var maxEl = document.getElementById("filterMaxPrice");
        if (minEl && minEl.value) params.min_price = minEl.value;
        else delete params.min_price;
        if (maxEl && maxEl.value) params.max_price = maxEl.value;
        else delete params.max_price;
        params.page = "1";
        // If there was a search query, include it
        var searchInput = document.getElementById("globalSearch");
        if (searchInput && searchInput.value.trim()) params.q = searchInput.value.trim();
        var qs = Object.keys(params).map(function (k) { return k + "=" + encodeURIComponent(params[k]); }).join("&");
        navigate("#/products?" + qs);
    }

    /* ---- Global search ---- */
    function initGlobalSearch() {
        var input = document.getElementById("globalSearch");
        if (!input) return;
        var debounceTimer;
        input.addEventListener("keydown", function (e) {
            if (e.key === "Enter") {
                clearTimeout(debounceTimer);
                var q = input.value.trim();
                if (q) navigate("#/products?q=" + encodeURIComponent(q));
                else navigate("#/products");
            }
        });
    }

    /* ---- Init ---- */
    function init() {
        // Cart sidebar toggles
        var cartToggle = document.getElementById("cartToggle");
        var cartClose = document.getElementById("cartClose");
        var cartOverlay = document.getElementById("cartOverlay");
        var checkoutBtn = document.getElementById("checkoutBtn");
        var clearCartBtn = document.getElementById("clearCartBtn");

        if (cartToggle) cartToggle.addEventListener("click", function () { toggleCart(true); });
        if (cartClose) cartClose.addEventListener("click", function () { toggleCart(false); });
        if (cartOverlay) cartOverlay.addEventListener("click", function () { toggleCart(false); });
        if (checkoutBtn) checkoutBtn.addEventListener("click", function () { toggleCart(false); navigate("#/cart"); });
        if (clearCartBtn) clearCartBtn.addEventListener("click", function () { clearCart(); });

        initGlobalSearch();
        loadCart();
        window.addEventListener("hashchange", router);
        router();
    }

    /* ---- Public API ---- */
    window.mkt = {
        addToCart: addToCart,
        updateQty: updateQty,
        removeFromCart: removeFromCart,
        navigate: navigate,
        submitReview: submitReview,
        placeOrder: placeOrder,
        applySort: applySort,
        applyPriceFilter: applyPriceFilter,
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
