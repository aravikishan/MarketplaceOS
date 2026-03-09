# MarketplaceOS

> E-commerce marketplace backend with product catalog, orders, and seller management.

MarketplaceOS is a full-featured marketplace platform built with Flask and SQLite. It provides
seller registration, product catalog management, shopping cart, order placement with payment
simulation, fulfillment workflow, product reviews, and platform-wide analytics.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [API Reference](#api-reference)
- [Frontend SPA](#frontend-spa)
- [Testing](#testing)
- [Docker](#docker)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### Seller Management
- Seller registration with store name, description, and contact info
- Seller profiles with product listings and ratings
- Seller dashboard with sales statistics, revenue tracking, and inventory alerts
- Seller activation/deactivation

### Product Catalog
- Product creation with name, description, pricing, SKU, and images
- Category hierarchy for organizing products
- Featured product flagging
- Compare-at pricing for sale indicators
- Inventory tracking with low-stock alerts
- Product search with text matching across name, description, and SKU
- Filtering by category, price range, and seller
- Sorting by price, rating, newest, and best-selling

### Shopping Cart
- Session-based cart management
- Add, update quantity, and remove items
- Cart size limits and inventory validation
- Persistent cart across page navigation

### Orders & Payments
- Order placement from cart contents
- Automatic tax calculation (8%)
- Free shipping on orders over $50
- Payment simulation with configurable success rate
- Payment retry for failed transactions
- Order number generation (MKT-YYYYMMDD-XXXXXX)

### Fulfillment Workflow
- Status transitions: pending -> paid -> shipped -> delivered
- Cancellation with automatic inventory restoration
- Seller-specific order views
- Order history with status tracking

### Reviews & Ratings
- Star ratings (1-5) with title and body text
- Verified purchase badges
- Automatic product rating recalculation
- Paginated review listings

### Platform Dashboard
- Gross Merchandise Value (GMV)
- Total orders, products, sellers, and reviews
- Order status breakdown
- Top-selling products

---

## Tech Stack

| Layer      | Technology              |
|------------|-------------------------|
| Backend    | Flask 3.x               |
| Database   | SQLite via Flask-SQLAlchemy |
| Frontend   | Vanilla JS SPA          |
| Styling    | Custom CSS              |
| Testing    | pytest + pytest-cov     |
| Container  | Docker + docker-compose |
| CI/CD      | GitHub Actions          |

---

## Quick Start

### Prerequisites
- Python 3.11+
- pip

### Option 1: Quick start script
```bash
chmod +x start.sh
./start.sh
```

### Option 2: Manual setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Start the application
python app.py
```

The application will be available at `http://localhost:8021`

### Option 3: Docker
```bash
docker-compose up --build
```

---

## Project Structure

```
marketplaceos/
├── app.py                    # Flask entry point with app factory
├── config.py                 # Application configuration
├── requirements.txt          # Python dependencies
├── Dockerfile                # Container image definition
├── docker-compose.yml        # Container orchestration
├── start.sh                  # Quick start script
├── LICENSE                   # MIT License
├── .gitignore                # Git ignore rules
├── .github/
│   └── workflows/
│       └── ci.yml            # CI/CD pipeline
├── models/
│   ├── __init__.py
│   ├── database.py           # SQLAlchemy setup and initialization
│   └── schemas.py            # Data models (Seller, Product, Category, Order, etc.)
├── routes/
│   ├── __init__.py
│   ├── api.py                # REST API endpoints
│   └── views.py              # Frontend serving routes
├── services/
│   ├── __init__.py
│   ├── catalog.py            # Product catalog service layer
│   └── order_engine.py       # Cart and order service layer
├── frontend/
│   ├── index.html            # SPA entry point
│   └── static/
│       ├── css/
│       │   └── app.css       # E-commerce theme styles
│       └── js/
│           └── app.js        # SPA application logic
├── tests/
│   ├── conftest.py           # Pytest fixtures
│   ├── test_api.py           # API endpoint tests
│   ├── test_models.py        # Data model tests
│   └── test_services.py      # Service layer tests
└── seed_data/
    └── data.json             # Sample marketplace data
```

---

## API Reference

### Health
| Method | Endpoint           | Description        |
|--------|--------------------|--------------------|
| GET    | /api/health        | Health check       |

### Categories
| Method | Endpoint                    | Description            |
|--------|-----------------------------|------------------------|
| GET    | /api/categories             | List all categories    |
| GET    | /api/categories/:id         | Get category detail    |
| POST   | /api/categories             | Create category        |

### Products
| Method | Endpoint                          | Description              |
|--------|-----------------------------------|--------------------------|
| GET    | /api/products                     | List products (paginated)|
| GET    | /api/products/search?q=           | Search products          |
| GET    | /api/products/featured            | Featured products        |
| GET    | /api/products/top                 | Top selling products     |
| GET    | /api/products/:id                 | Product detail           |
| POST   | /api/products                     | Create product           |
| PUT    | /api/products/:id/inventory       | Update inventory         |
| GET    | /api/products/low-stock           | Low stock products       |

### Reviews
| Method | Endpoint                           | Description         |
|--------|-------------------------------------|---------------------|
| GET    | /api/products/:id/reviews           | List reviews        |
| POST   | /api/products/:id/reviews           | Add review          |

### Sellers
| Method | Endpoint                    | Description            |
|--------|-----------------------------|------------------------|
| GET    | /api/sellers                | List sellers           |
| GET    | /api/sellers/:id            | Seller detail          |
| POST   | /api/sellers                | Register seller        |
| PUT    | /api/sellers/:id            | Update seller          |
| GET    | /api/sellers/:id/stats      | Seller statistics      |

### Cart
| Method | Endpoint                         | Description            |
|--------|----------------------------------|------------------------|
| GET    | /api/cart/:session_id             | Get cart contents      |
| POST   | /api/cart/:session_id/add         | Add item to cart       |
| PUT    | /api/cart/:session_id/update      | Update item quantity   |
| DELETE | /api/cart/:session_id/remove      | Remove item from cart  |
| DELETE | /api/cart/:session_id/clear       | Clear entire cart      |

### Orders
| Method | Endpoint                            | Description             |
|--------|--------------------------------------|-------------------------|
| GET    | /api/orders                          | List orders             |
| GET    | /api/orders/:id                      | Order detail            |
| GET    | /api/orders/by-number/:number        | Look up by order number |
| POST   | /api/orders                          | Place order             |
| PUT    | /api/orders/:id/status               | Update order status     |
| POST   | /api/orders/:id/retry-payment        | Retry failed payment    |

### Dashboard
| Method | Endpoint               | Description              |
|--------|------------------------|--------------------------|
| GET    | /api/dashboard/stats   | Platform-wide statistics |

---

## Frontend SPA

The frontend is a single-page application using hash-based routing:

| Route           | View                                |
|-----------------|-------------------------------------|
| #/              | Homepage with featured products     |
| #/products      | Product grid with search and filter |
| #/product/:id   | Product detail with reviews         |
| #/cart          | Shopping cart with checkout          |
| #/orders        | Order history with status tracking  |
| #/sellers       | Seller directory                    |
| #/seller/:id    | Seller store page with stats        |

### Features
- Real-time cart sidebar with quantity controls
- Global product search
- Category filtering with pill navigation
- Price range filtering
- Sort by price, rating, newest, best-selling
- Star rating input for reviews
- Toast notifications for user feedback
- Responsive design for mobile and desktop

---

## Testing

Run the full test suite:
```bash
pytest tests/ -v --tb=short --cov=. --cov-report=term-missing
```

The test suite includes 25+ tests covering:
- API endpoint validation (CRUD operations, error handling)
- Data model serialization (to_dict, to_summary)
- Service layer logic (search, cart, orders, reviews)
- Edge cases (empty cart, invalid transitions, duplicate entries)

---

## Docker

### Build and run
```bash
docker build -t marketplaceos .
docker run -p 8021:8021 marketplaceos
```

### Docker Compose
```bash
docker-compose up --build
```

The Docker setup includes:
- Health check configuration
- Persistent volume for SQLite database
- Automatic restart policy

---

## Architecture

```
┌─────────────────────────────────────┐
│           Frontend SPA              │
│      (Vanilla JS + CSS)            │
└─────────────┬───────────────────────┘
              │ HTTP/JSON
┌─────────────┴───────────────────────┐
│         Flask Routes                │
│   ┌──────────┐  ┌──────────────┐    │
│   │  api.py   │  │  views.py    │    │
│   └─────┬────┘  └──────────────┘    │
│         │                           │
│   ┌─────┴────────────────────┐      │
│   │     Service Layer        │      │
│   │  ┌──────────┐ ┌────────┐ │      │
│   │  │catalog.py│ │order_  ││      │
│   │  │          │ │engine  ││      │
│   │  └──────────┘ └────────┘ │      │
│   └──────────┬───────────────┘      │
│              │                      │
│   ┌──────────┴───────────────┐      │
│   │   SQLAlchemy Models      │      │
│   │   (schemas.py)           │      │
│   └──────────┬───────────────┘      │
│              │                      │
│   ┌──────────┴───────────────┐      │
│   │      SQLite Database     │      │
│   └──────────────────────────┘      │
└─────────────────────────────────────┘
```

### Design Principles
- **Service Layer Pattern**: Business logic is encapsulated in service classes
  (CatalogService, OrderEngine), keeping routes thin.
- **App Factory Pattern**: `create_app()` enables clean testing with separate
  in-memory databases.
- **Session-based Cart**: Shopping carts are keyed by session ID, enabling
  guest checkout without authentication.
- **Workflow Engine**: Order status transitions are validated against a
  configurable state machine defined in config.py.
- **Seed Data**: JSON-based seed data enables consistent demo environments.

---

## Configuration

Environment variables:

| Variable               | Default                | Description                |
|------------------------|------------------------|----------------------------|
| MARKETPLACEOS_PORT     | 8021                 | Server port                |
| MARKETPLACEOS_DEBUG    | false                  | Debug mode                 |
| DATABASE_URL           | sqlite:///instance/... | Database connection string |
| SECRET_KEY             | (dev key)              | Flask secret key           |
| PAYMENT_SUCCESS_RATE   | 0.90                   | Simulated payment success  |
| LOW_STOCK_THRESHOLD    | 10                     | Low stock alert threshold  |
| MAX_CART_ITEMS         | 50                     | Maximum cart items         |
| DEFAULT_PAGE_SIZE      | 20                     | Default pagination size    |
| MAX_PAGE_SIZE          | 100                    | Maximum pagination size    |

---

## Resume Alignment

This project demonstrates expertise in:
- **E-commerce platforms**: Full marketplace lifecycle from catalog to fulfillment
- **Marketplace-oriented products**: Multi-seller architecture with seller dashboards
- **Catalog management**: Hierarchical categories, search, filtering, and sorting
- **Digital ecosystems**: Platform dashboard with GMV, seller, and product analytics
- **Partner integrations**: Seller onboarding, order routing, and revenue tracking
- **API design**: RESTful endpoints with consistent error handling and pagination
- **Full-stack development**: Backend services + SPA frontend
- **Testing**: Comprehensive test coverage with pytest

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Run tests: `pytest tests/ -v`
4. Commit changes: `git commit -m "Add amazing feature"`
5. Push to branch: `git push origin feature/amazing-feature`
6. Open a Pull Request

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
