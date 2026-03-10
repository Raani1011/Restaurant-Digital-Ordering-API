import logging
import json
from flask import Flask, jsonify, request
from app.config import config
from app.database import init_db


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["JSON_SORT_KEYS"] = False

    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # Init DB
    init_db()

    # Seed default data
    from app.services.auth_service import seed_admin_if_missing
    from app.services.menu_service import seed_menu
    from app.services.table_service import seed_tables
    seed_admin_if_missing()
    seed_menu()
    seed_tables(10)

    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.menu_routes import menu_bp
    from app.routes.cart_routes import cart_bp
    from app.routes.order_routes import order_bp, kitchen_bp
    from app.routes.billing_routes import billing_bp, analytics_bp
    from app.routes.table_routes import tables_bp

    for bp in [auth_bp, menu_bp, cart_bp, order_bp, kitchen_bp, billing_bp, analytics_bp, tables_bp]:
        app.register_blueprint(bp)

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "Restaurant Digital Ordering API"})

    # ── OpenAPI / Swagger spec ────────────────────────────────────────────────
    @app.get("/openapi.json")
    def openapi_spec():
        spec = build_openapi_spec(request.host_url.rstrip("/"))
        return jsonify(spec)

    @app.get("/docs")
    def swagger_ui():
        html = """<!DOCTYPE html>
<html>
<head>
  <title>Restaurant API Docs</title>
  <meta charset="utf-8"/>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/swagger-ui/5.9.0/swagger-ui.min.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/swagger-ui/5.9.0/swagger-ui-bundle.min.js"></script>
  <script>
    SwaggerUIBundle({
      url: "/openapi.json",
      dom_id: "#swagger-ui",
      presets: [SwaggerUIBundle.presets.apis, SwaggerUIBundle.SwaggerUIStandalonePreset],
      layout: "BaseLayout",
      deepLinking: true,
    });
  </script>
</body>
</html>"""
        from flask import Response
        return Response(html, mimetype="text/html")

    # ── Error handlers ────────────────────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"status": "error", "message": "Endpoint not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"status": "error", "message": "Method not allowed"}), 405

    @app.errorhandler(500)
    def server_error(e):
        logging.getLogger(__name__).exception("Unhandled error")
        return jsonify({"status": "error", "message": "Internal server error"}), 500

    return app


def build_openapi_spec(server_url: str) -> dict:
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "Restaurant Digital Ordering System API",
            "version": "1.0.0",
            "description": (
                "Production REST API for a QR-code based restaurant digital ordering system. "
                "Customers scan a QR code on their table and can browse the menu, manage a cart, "
                "and place orders directly to the kitchen. Staff use JWT-authenticated endpoints "
                "to manage menus, update order status, and view analytics."
            ),
        },
        "servers": [{"url": server_url}],
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                    "description": "Obtain token via POST /auth/login",
                }
            },
            "schemas": {
                "MenuItem": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "category": {"type": "string", "enum": [
                            "Veg Starters", "Non-Veg Starters", "Mocktails",
                            "Main Course", "Desserts", "Beverages"
                        ]},
                        "price": {"type": "number"},
                        "is_available": {"type": "boolean"},
                        "is_vegetarian": {"type": "boolean"},
                        "preparation_time": {"type": "integer", "description": "Minutes"},
                    }
                },
                "Order": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "table_id": {"type": "integer"},
                        "table_number": {"type": "integer"},
                        "status": {"type": "string", "enum": [
                            "Pending", "Preparing", "Ready", "Delivered", "Cancelled"
                        ]},
                        "total_amount": {"type": "number"},
                        "placed_at": {"type": "string", "format": "date-time"},
                        "items": {"type": "array", "items": {"type": "object"}},
                    }
                },
                "Error": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "example": "error"},
                        "message": {"type": "string"},
                    }
                },
                "Success": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "example": "success"},
                        "message": {"type": "string"},
                        "data": {"type": "object"},
                    }
                }
            }
        },
        "paths": {
            "/health": {
                "get": {"tags": ["System"], "summary": "Health check", "responses": {"200": {"description": "OK"}}}
            },
            "/auth/login": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Login and get JWT token",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["username", "password"],
                        "properties": {
                            "username": {"type": "string", "example": "admin"},
                            "password": {"type": "string", "example": "admin123"},
                        }
                    }}}},
                    "responses": {"200": {"description": "JWT token"}}
                }
            },
            "/auth/register": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Register staff user (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["username", "password", "role"],
                        "properties": {
                            "username": {"type": "string"},
                            "password": {"type": "string"},
                            "role": {"type": "string", "enum": ["admin", "kitchen", "waiter"]},
                            "full_name": {"type": "string"},
                        }
                    }}}},
                    "responses": {"201": {"description": "User created"}}
                }
            },
            "/menu": {
                "get": {
                    "tags": ["Menu"],
                    "summary": "Get all menu items",
                    "parameters": [
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
                        {"name": "per_page", "in": "query", "schema": {"type": "integer", "default": 10}},
                        {"name": "all", "in": "query", "schema": {"type": "boolean"}, "description": "Include unavailable items"},
                    ],
                    "responses": {"200": {"description": "Menu items with pagination"}}
                },
                "post": {
                    "tags": ["Menu"],
                    "summary": "Add menu item (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "$ref": "#/components/schemas/MenuItem"
                    }}}},
                    "responses": {"201": {"description": "Item created"}}
                }
            },
            "/menu/categories": {
                "get": {"tags": ["Menu"], "summary": "List all categories", "responses": {"200": {"description": "Categories"}}}
            },
            "/menu/category/{category}": {
                "get": {
                    "tags": ["Menu"],
                    "summary": "Get items by category",
                    "parameters": [
                        {"name": "category", "in": "path", "required": True, "schema": {"type": "string"}},
                        {"name": "page", "in": "query", "schema": {"type": "integer"}},
                    ],
                    "responses": {"200": {"description": "Items in category"}}
                }
            },
            "/menu/{id}": {
                "get": {
                    "tags": ["Menu"], "summary": "Get single menu item",
                    "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Menu item"}}
                },
                "put": {
                    "tags": ["Menu"], "summary": "Update menu item (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object"}}}},
                    "responses": {"200": {"description": "Updated item"}}
                },
                "delete": {
                    "tags": ["Menu"], "summary": "Delete menu item (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Deleted"}}
                }
            },
            "/cart/{table_id}": {
                "get": {
                    "tags": ["Cart"],
                    "summary": "View cart for a table",
                    "parameters": [{"name": "table_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Cart contents"}}
                }
            },
            "/cart/add": {
                "post": {
                    "tags": ["Cart"],
                    "summary": "Add item to cart",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["table_id", "menu_item_id"],
                        "properties": {
                            "table_id": {"type": "integer"},
                            "menu_item_id": {"type": "integer"},
                            "quantity": {"type": "integer", "default": 1},
                            "special_instructions": {"type": "string"},
                        }
                    }}}},
                    "responses": {"201": {"description": "Item added"}}
                }
            },
            "/cart/remove": {
                "delete": {
                    "tags": ["Cart"],
                    "summary": "Remove item from cart",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["table_id", "menu_item_id"],
                        "properties": {
                            "table_id": {"type": "integer"},
                            "menu_item_id": {"type": "integer"},
                        }
                    }}}},
                    "responses": {"200": {"description": "Item removed"}}
                }
            },
            "/cart/update-quantity": {
                "put": {
                    "tags": ["Cart"],
                    "summary": "Update item quantity (quantity=0 removes)",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["table_id", "menu_item_id", "quantity"],
                        "properties": {
                            "table_id": {"type": "integer"},
                            "menu_item_id": {"type": "integer"},
                            "quantity": {"type": "integer"},
                        }
                    }}}},
                    "responses": {"200": {"description": "Updated cart"}}
                }
            },
            "/orders": {
                "post": {
                    "tags": ["Orders"],
                    "summary": "Place an order from cart",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["table_id"],
                        "properties": {
                            "table_id": {"type": "integer"},
                            "special_instructions": {"type": "string"},
                        }
                    }}}},
                    "responses": {"201": {"description": "Order placed", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Order"}}}}}
                }
            },
            "/orders/{order_id}": {
                "get": {
                    "tags": ["Orders"],
                    "summary": "Get order by ID",
                    "parameters": [{"name": "order_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Order details"}}
                }
            },
            "/orders/table/{table_id}": {
                "get": {
                    "tags": ["Orders"],
                    "summary": "Get all orders for a table",
                    "parameters": [{"name": "table_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Orders list"}}
                }
            },
            "/orders/{order_id}/status": {
                "put": {
                    "tags": ["Orders"],
                    "summary": "Update order status (Kitchen/Admin only)",
                    "security": [{"bearerAuth": []}],
                    "parameters": [{"name": "order_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["status"],
                        "properties": {
                            "status": {"type": "string", "enum": ["Preparing", "Ready", "Delivered", "Cancelled"]},
                        }
                    }}}},
                    "responses": {"200": {"description": "Updated order"}}
                }
            },
            "/kitchen/orders": {
                "get": {
                    "tags": ["Kitchen Dashboard"],
                    "summary": "Get active kitchen orders",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {"name": "status", "in": "query", "schema": {"type": "string"}},
                        {"name": "page", "in": "query", "schema": {"type": "integer"}},
                    ],
                    "responses": {"200": {"description": "Kitchen orders"}}
                }
            },
            "/kitchen/events": {
                "get": {
                    "tags": ["Kitchen Dashboard"],
                    "summary": "Server-Sent Events stream for real-time updates",
                    "security": [{"bearerAuth": []}],
                    "responses": {"200": {"description": "SSE stream", "content": {"text/event-stream": {"schema": {"type": "string"}}}}}
                }
            },
            "/bill/{table_id}": {
                "get": {
                    "tags": ["Billing"],
                    "summary": "Generate bill for a table (includes tax and service charge)",
                    "parameters": [{"name": "table_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Itemized bill"}}
                }
            },
            "/analytics": {
                "get": {
                    "tags": ["Analytics"],
                    "summary": "Revenue and order analytics (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "parameters": [{"name": "days", "in": "query", "schema": {"type": "integer", "default": 7}}],
                    "responses": {"200": {"description": "Analytics data"}}
                }
            },
            "/tables": {
                "get": {
                    "tags": ["Tables"],
                    "summary": "List all tables (Staff only)",
                    "security": [{"bearerAuth": []}],
                    "responses": {"200": {"description": "Tables list"}}
                },
                "post": {
                    "tags": ["Tables"],
                    "summary": "Add table (Admin only)",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["table_number"],
                        "properties": {
                            "table_number": {"type": "integer"},
                            "capacity": {"type": "integer", "default": 4},
                        }
                    }}}},
                    "responses": {"201": {"description": "Table created"}}
                }
            },
            "/tables/{table_number}/qr": {
                "get": {
                    "tags": ["Tables"],
                    "summary": "Get QR code PNG for a table",
                    "parameters": [
                        {"name": "table_number", "in": "path", "required": True, "schema": {"type": "integer"}},
                        {"name": "format", "in": "query", "schema": {"type": "string", "enum": ["png", "base64"]}, "description": "Response format"},
                    ],
                    "responses": {
                        "200": {"description": "QR code image (PNG) or base64 JSON"}
                    }
                }
            },
        }
    }