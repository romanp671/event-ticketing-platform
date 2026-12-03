# FastAPI Application

## Setup

- Start the existing PostgreSQL, MongoDB and Redis containers.
- Load the SQL schema, sample data and purchase function, and MongoDB sample documents if not already loaded.
- Install the libraries in `redis_tasks/requirements-redis.txt`.
- Run from the root of the repository in PowerShell:

```powershell
$env:PGHOST = "127.0.0.1"
$env:MONGO_URL = "mongodb://127.0.0.1:27017"
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
$env:PGPASSWORD = Read-Host "PostgreSQL development password"
py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs to test the API.

## Design

- PostgreSQL stores accounts, venues, events, ticket inventory, orders and simulated payments.
- MongoDB stores event descriptions, category-specific content and reviews.
- Redis caches event details for 60 seconds and records event views in a sorted set.
- The event details endpoint uses the existing Redis cache function to combine PostgreSQL and MongoDB data on a miss.
- The order endpoint calls the existing purchase_tickets SQL function. Successful purchases invalidate the cache after commit.
- The review and admin update endpoints also invalidate affected cache entries.

## Demonstration

- GET /events
- GET /events/101 twice (miss then hit if cache is initially empty)
- GET /events/101/content
- GET /trending
- GET /users/1/orders
- GET /admin/inventory and /admin/sales (use X-Admin-Id: 5 with original seed data)
- POST /users, /orders and /events/101/reviews using sample values if desired. These modify the demo database.

## Limitations

- Local classroom prototype. Payments are simulated. No login or verified identity; user IDs are supplied by the caller and the admin header only checks the database role. Never expose this API publicly or use real customer data.
- New events are created across PostgreSQL and MongoDB; there is no distributed transaction. A partial failure may need reconciliation.
- Cache invalidation after an update is best effort and concurrent requests can race; TTL limits ordinary staleness.
- Admin event management changes status; ticket management changes price and capacity. No physical deletion of events with orders.
- API live testing must be completed on the local Docker setup.
