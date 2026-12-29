# Operational Runbook

## 1. Environment Setup

### Prerequisites
- Docker Desktop (or PostgreSQL 14+ installed locally)
- Node.js 18+ and npm
- Python 3.10+

### Database Setup
Option A — Docker:
```bash
docker compose up -d
```

Option B — Local PostgreSQL:
```bash
createdb candidate_search
psql -d candidate_search -f database/001_schema.sql
psql -d candidate_search -f database/002_seed.sql
```

Optional Row-Level Security (apply only if running the API under a dedicated non-superuser role):
```bash
psql -d candidate_search -f database/004_rls_optional.sql
```

### Frontend Configuration
Copy `frontend/.env.example` to `frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:5000
```
Then run:
```bash
cd frontend
npm install
npm run dev
```

### Python Scripts Configuration
Copy `scripts/.env.example` to `scripts/.env`:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/candidate_search
```
Then install dependencies:
```bash
cd scripts
pip install -r requirements.txt
```

## 2. Benchmarking (Task 13)

Generate data in stages so you can see how latency changes with table size:
```bash
python generate_data.py --rows 100000 --batch-size 50000
python benchmark.py --duration 30 --readers 8 --insert-batch 500

python generate_data.py --rows 900000 --batch-size 100000   # ~1M total
python benchmark.py --duration 30 --readers 8 --insert-batch 500

# Optional if disk/RAM allows:
# python generate_data.py --rows 9000000 --batch-size 100000  # ~10M total
# python benchmark.py --duration 30 --readers 8 --insert-batch 500
```

Each run writes a JSON report to `scripts/reports/bench_<timestamp>.json` containing:
- OS, CPU count, Python version, PostgreSQL version, and row count before the run
- Total requests, requests/sec, average and p95 latency (overall and per scenario)
- Concurrent insert count, insert rate (rows/sec), and read/insert error counts

### Hardware & Results Template
Record your actual run environment and results here before submitting:
- CPU / RAM / Storage: *(fill in after running)*
- OS / PostgreSQL version: *(from JSON report)*
- Max rows tested: *(e.g., 100k / 1M / 10M)*
- Observed bottlenecks & limitations: *(check `EXPLAIN (ANALYZE, BUFFERS)` from `database/003_reference_queries.sql`)*

## 3. Data Isolation Verification (Task 14)

```bash
cd scripts
python test_tenant_isolation.py
```

The script verifies:
1. Concurrent batch inserts for Tenant 1 and Tenant 2 complete without errors.
2. Tenant 1 queries return 0 rows belonging to Tenant 2 (and vice versa).
3. Direct lookup by another tenant's candidate ID combined with the caller's `tenant_id` returns no row.
4. Identical emails can exist independently across tenants (`UNIQUE (tenant_id, email)`).
5. Synthetic test records are cleaned up afterward.

## 4. Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Frontend shows "Unable to reach the server" | Backend API not running or CORS not configured | Start the API on `VITE_API_BASE_URL` and allow `http://localhost:5173` in CORS |
| Frontend redirects back to Login immediately | Token expired or backend returned `401` | Re-login; verify JWT clock skew, issuer, audience, and signing key |
| `psycopg` connection refused | PostgreSQL container not started | Run `docker compose up -d` and check `docker compose ps` |
| Slow `COUNT(*)` at 1M+ rows | Exact count scans many index/heap entries | Expected on PostgreSQL MVCC; inspect `EXPLAIN ANALYZE` and consider covering indexes or estimated counts for very large unselective filters |
| Slow `ILIKE '%location%'` | Leading wildcard misses btree index | Ensure `pg_trgm` extension and `idx_candidates_location_trgm` exist |

## 5. Technical Decisions & Trade-offs

- **Multi-tenancy approach:** Shared database, shared schema with a `tenant_id` column on every table and composite indexes leading with `tenant_id`. Chosen over schema-per-tenant or database-per-tenant because it scales to many tenants without migration fan-out or connection-pool explosion. Optional RLS (`004_rls_optional.sql`) adds a DB-level safety net.
- **Indexing:** Composite indexes start with `tenant_id` so searches stay inside the tenant slice. `idx_candidates_tenant_last_login_at` is a partial index (`WHERE last_login_at IS NOT NULL`) to keep it smaller and faster.
- **NULL `last_login_at`:** Never-logged-in candidates are stored with `NULL` and intentionally excluded when `lastLoginFrom` or `lastLoginTo` is supplied.
- **Bulk generation:** `generate_data.py` uses PostgreSQL `COPY` instead of row-by-row `INSERT` so large test volumes finish quickly.
- **Frontend state:** Filter state is mirrored to URL query params so searches are shareable/reloadable, and location input is debounced (350ms) with `AbortController` to prevent stale responses.

## 6. Incomplete Work & Next Steps

- **ASP.NET Core Web API (`backend/`)**: Not implemented in this repo yet. Needs to implement Tasks 1–10 with EF Core or Dapper, BCrypt/Argon2/PBKDF2 password hashing, JWT auth reading `tenant_id` + `sub` from claims, and `[Authorize]` on all candidate routes.
- **Refresh tokens & Swagger**: Optional bonus items to add with the .NET backend.
- **Unit/integration tests for backend query builder**: Add once the backend project exists.
