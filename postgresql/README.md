# PostgreSQL – Part A

This is a local prototype for the event ticketing platform. The seven tables and column names match the latest Mermaid ER diagram. Sample event IDs 101–106 and customer IDs 1–3 align with the proposed MongoDB documents. All data and payments are fictional. Demo accounts cannot be used for password authentication; implement real password hashing in the API if needed. The purchase function handles one ticket type per call; the schema also supports orders containing multiple ticket types. The API should validate event eligibility, authorization, and invalidate affected cache keys after commit. Venue capacity across ticket types is maintained by the application, not a cross-table constraint in this schema.

## Run from VS Code PowerShell

Use a fresh local PostgreSQL 16 container for this portion only if your team has not already configured PostgreSQL. Docker Desktop must be running. The development password is for local use only; do not use it in a deployed application. Port 5433 on Windows avoids a common conflict with a local PostgreSQL installation. If your team already has PostgreSQL, use its existing connection settings instead and load the same files into a fresh project database.

```powershell
cd "$HOME\EventProject"
docker run --name ticketing-pg -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=local_dev_only -e POSTGRES_DB=event_ticketing -p 127.0.0.1:5433:5432 -d postgres:16
docker exec ticketing-pg pg_isready -U postgres -d event_ticketing
```

Repeat the readiness check until it reports accepting connections. Then run each command and confirm there are no errors before proceeding:

```powershell
Get-Content -Raw postgresql/schema.sql | docker exec -i ticketing-pg psql -X -v ON_ERROR_STOP=1 -U postgres -d event_ticketing
Get-Content -Raw postgresql/sample_data.sql | docker exec -i ticketing-pg psql -X -v ON_ERROR_STOP=1 -U postgres -d event_ticketing
Get-Content -Raw postgresql/queries.sql | docker exec -i ticketing-pg psql -X -v ON_ERROR_STOP=1 -U postgres -d event_ticketing
Get-Content -Raw postgresql/transaction.sql | docker exec -i ticketing-pg psql -X -v ON_ERROR_STOP=1 -U postgres -d event_ticketing
Get-Content -Raw postgresql/test_transaction.sql | docker exec -i ticketing-pg psql -X -v ON_ERROR_STOP=1 -U postgres -d event_ticketing
```

The schema and seed files are intended for one-time use on an empty database. The test script performs a real committed purchase each time, so rerunning it changes inventory and sales. Run the reporting queries again after testing if desired. If already using a team database, do not seed or test on shared data without coordinating first.

## Expected initial results (calculated, not executed)

- Q1: Music Festival and Basketball Game at venue 1.
- Q2: 3 order item rows for customer 1 (6 tickets total).
- Q3: Event 101: 7; 102: 3; 103: 4; 104: 2; 105: 1; 106: 0.
- Q4: Event 101: 250 total, 243 remaining.
- Q5: Event 101: $240; 102: $135; 103: $80; 104: $20; 105: $25; 106: $0.
- Q6: User 1: 6; user 2: 5; user 3: 4; user 4: 2.
- Q7: Events 101 and 103 when threshold is greater than 3 tickets.
- Q8: October 2026: $120; November 2026: $380.
- Transaction test: ticket type 1 starts at 194 remaining. Inside transaction: 192. After rollback: 194. After commit: 192. Counts before/after rollback: 6 orders, 8 order items, 6 payments; after commit: 7, 9, 7. Sequence IDs can skip after rollback; this is normal.

These values are hand-calculated from the seed data, not PostgreSQL execution results. Capture actual terminal output for the report.

## Integration settings

Local database: `event_ticketing`, host `127.0.0.1`, port `5433`, user `postgres`. Use environment variables for passwords in the API. If FastAPI runs in Docker Compose later, use the Compose service name and internal port 5432 instead. PostgreSQL is the authoritative inventory source; Redis should not be consulted to approve ticket purchases.
