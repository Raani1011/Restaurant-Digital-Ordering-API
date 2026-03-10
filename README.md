# 🍽️ Restaurant Digital Ordering System — REST API

A production-grade REST API for a **QR-code based restaurant digital ordering system** built with Flask, SQLite, and JWT authentication.

Customers scan a QR code on their table → browse the menu → add to cart → place order directly to the kitchen. No waiter interaction needed for ordering.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Framework | Flask 3.1 |
| Database | SQLite (via raw `sqlite3`, WAL mode) |
| Auth | JWT (PyJWT) + PBKDF2-SHA256 password hashing |
| Real-time | Server-Sent Events (SSE) |
| QR Codes | `qrcode` + `Pillow` |
| API Docs | Swagger UI (built-in at `/docs`) |

---

## 📁 Project Structure

```
restaurant_api/
├── run.py                        # Entry point — python run.py
├── requirements.txt
│
└── app/
    ├── __init__.py               # Flask app factory + Swagger UI + OpenAPI spec
    ├── config.py                 # App configuration
    ├── database.py               # SQLite schema + connection manager
    │
    ├── middleware/
    │   └── auth.py               # JWT auth + role-based decorators
    │
    ├── routes/                   # URL handlers (controllers)
    │   ├── auth_routes.py
    │   ├── menu_routes.py
    │   ├── cart_routes.py
    │   ├── order_routes.py
    │   ├── billing_routes.py
    │   └── table_routes.py
    │
    ├── services/                 # Business logic layer
    │   ├── auth_service.py
    │   ├── menu_service.py
    │   ├── cart_service.py
    │   ├── order_service.py
    │   ├── billing_service.py
    │   └── table_service.py
    │
    └── utils/
        ├── validators.py         # Input validation + response helpers
        ├── qr_generator.py       # QR code image generation
        └── events.py             # Server-Sent Events broadcaster
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/restaurant-digital-ordering-api.git
cd restaurant-digital-ordering-api
```

### 2. Create and activate virtual environment

```bash
# Windows
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the server

```bash
python run.py
```

Server starts at **http://localhost:5000**

On first run, the API automatically:
- ✅ Creates all 6 database tables
- ✅ Seeds **20 menu items** across 6 categories
- ✅ Creates **10 tables** (Table 1–10) with unique QR codes
- ✅ Creates default staff accounts

### 5. Open Swagger UI

Go to **http://localhost:5000/docs** for interactive API documentation.

---

## 🔑 Default Accounts

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Kitchen | `kitchen` | `kitchen123` |

> ⚠️ Change these credentials in production!

---

## 📡 API Endpoints (31 total)

### Auth
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/login` | None | Login, receive JWT token |
| POST | `/auth/register` | Admin | Register new staff member |
| GET | `/auth/me` | Staff | Get current user info |

### Menu
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/menu` | None | All menu items (paginated) |
| GET | `/menu/categories` | None | List all 6 categories |
| GET | `/menu/category/{category}` | None | Filter by category |
| GET | `/menu/{id}` | None | Single menu item |
| POST | `/menu` | Admin | Add new menu item |
| PUT | `/menu/{id}` | Admin | Update menu item |
| DELETE | `/menu/{id}` | Admin | Delete menu item |

### Cart
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/cart/{table_id}` | None | View cart for a table |
| POST | `/cart/add` | None | Add item (upserts quantity) |
| PUT | `/cart/update-quantity` | None | Update qty (0 = remove) |
| DELETE | `/cart/remove` | None | Remove specific item |
| DELETE | `/cart/clear/{table_id}` | None | Clear entire cart |

### Orders
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/orders` | None | Place order from cart |
| GET | `/orders/{order_id}` | None | Get order details |
| GET | `/orders/table/{table_id}` | None | All orders for a table |
| PUT | `/orders/{order_id}/status` | Kitchen | Update order status |

### Kitchen Dashboard
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/kitchen/orders` | Kitchen | View all active orders |
| GET | `/kitchen/events` | Kitchen | SSE real-time stream |

### Billing & Analytics
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/bill/{table_id}` | None | Generate bill with tax |
| GET | `/analytics` | Admin | Revenue & sales analytics |

### Tables
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/tables` | Staff | List all tables |
| POST | `/tables` | Admin | Create new table |
| GET | `/tables/{table_id}` | None | Get table info |
| GET | `/tables/{table_number}/qr` | None | Get QR code (PNG) |
| POST | `/tables/seed` | Admin | Seed default 10 tables |

### System
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/health` | None | Health check |
| GET | `/docs` | None | Swagger UI |
| GET | `/openapi.json` | None | OpenAPI 3.0 spec |

---

## 🔒 Authentication

All protected endpoints require a **Bearer token** in the Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

Get a token by calling `POST /auth/login`.

### Role Permissions

| Role | Access |
|---|---|
| `admin` | Full access to all endpoints |
| `kitchen` | Kitchen dashboard + order status updates |
| `waiter` | View-only staff endpoints |

---

## 🧾 Billing

Bills are auto-calculated with:

```
Subtotal        = sum of all delivered order items
GST             = 5% of subtotal
Service Charge  = 10% of subtotal
─────────────────────────────────
Grand Total     = Subtotal + GST + Service Charge
```

---

## 📦 Order Status Flow

```
Pending ──► Preparing ──► Ready ──► Delivered
   │              │
   └──► Cancelled └──► Cancelled
```

Invalid transitions return `400` with the list of allowed next states.

---

## 🗄️ Database Schema

| Table | Purpose |
|---|---|
| `restaurant_tables` | Table info + QR tokens |
| `users` | Staff accounts + hashed passwords |
| `menu_items` | Full menu with categories + pricing |
| `cart` | Per-table cart items (UNIQUE on table+item) |
| `orders` | Placed orders with status |
| `order_items` | Line items within each order |

---

## ✨ Features

- 🔐 **JWT authentication** with role-based access control
- 📱 **QR code generation** per table (PNG + base64 formats)
- ⚡ **Server-Sent Events** for real-time kitchen dashboard
- 📊 **Analytics endpoint** — top items, daily revenue, category breakdown
- ✅ **Input validation** with detailed error messages
- 📄 **Pagination** on all list endpoints
- 🔄 **Cart upsert** — adding same item increases quantity
- 🛡️ **Status transition guards** — prevents invalid order state changes
- 📖 **Swagger UI** built-in at `/docs`
- 🗃️ **WAL mode SQLite** for concurrent read access

---

## 📬 Quick API Examples

**Login:**
```bash
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

**Browse Menu:**
```bash
curl http://localhost:5000/menu
```

**Add to Cart:**
```bash
curl -X POST http://localhost:5000/cart/add \
  -H "Content-Type: application/json" \
  -d '{"table_id": 1, "menu_item_id": 1, "quantity": 2}'
```

**Place Order:**
```bash
curl -X POST http://localhost:5000/orders \
  -H "Content-Type: application/json" \
  -d '{"table_id": 1}'
```

---

## ⚙️ Environment Variables

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | auto-generated | JWT signing secret |
| `DATABASE_URL` | `restaurant.db` | SQLite file path |
| `DEBUG` | `false` | Flask debug mode |

---

## 🏗️ Architecture

```
HTTP Request
     │
     ▼
Routes (app/routes/)        ← URL mapping, request/response parsing
     │
     ▼
Services (app/services/)    ← Business logic, validation, DB operations
     │
     ▼
Database (app/database.py)  ← Raw SQLite via context manager
```

**Key design decisions:**
- **No ORM** — raw `sqlite3` for clarity and full control
- **WAL mode** — concurrent reads without blocking writes
- **SSE over WebSocket** — real-time updates with zero extra dependencies
- **PBKDF2-SHA256** — secure password hashing without bcrypt

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).