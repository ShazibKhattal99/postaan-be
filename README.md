# ShopKart API

This is an independent backend project. It is intentionally separate from the
ShopKart React storefront repository.

FastAPI backend for ShopKart. The backend starts as a modular monolith: one
deployable service with strong module boundaries. This keeps hosting simple and
free while allowing catalog, orders, inventory, payments, notifications, and
reporting to become independent services later if scale requires it.

## Local setup

```bash
cd backend
python -m venv .venv
\.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn shopkart_api.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the OpenAPI UI.

The default database is local SQLite. Set `SHOPKART_DATABASE_URL` to a
PostgreSQL connection string for Supabase or another hosted PostgreSQL service.
The API currently supports COD checkout only, matching the React application.

## API coverage

The first backend slice includes authentication, profile and address management,
catalog browsing, cart quantity rules, COD checkout with idempotency, stock
reservation, order timelines, cancellation, seven-day returns, delivered-order
reviews, support complaints, notifications, admin catalog/category/product
management, warehouse refill, offers, campaigns, and sales analytics.

Before production, replace the development seed credentials, set a strong JWT
secret, enable HTTPS, add Alembic migrations, configure Supabase Row Level
Security for direct database access, and connect the React app to the API
through an authenticated client.

## Engineering rules

- Routes translate HTTP; business rules live in application services.
- Repositories abstract persistence; routes never access a database directly.
- Dependencies are composed in `api/dependencies.py`.
- Domain code must not depend on FastAPI, SQLAlchemy, or transport details.
- Use typed request/response schemas and explicit error contracts.
- Add unit tests for business rules and API tests for route contracts.
- Keep secrets in environment variables, never in source control.
