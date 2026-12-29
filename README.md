# Candidate Search Assessment

End-to-end workspace for the Candidate Search Engineering Assessment:

- `database/` — PostgreSQL multi-tenant schema, indexes, seed data, reference SQL queries, and optional RLS policy.
- `frontend/` — React + TypeScript (Vite) UI for login and filterable/sortable/paginated candidate search.
- `scripts/` — Python scripts for staged bulk data generation, concurrent search/insert benchmarking (Task 13), and multi-tenant isolation checks (Task 14).
- `docker-compose.yml` — Local PostgreSQL 16 setup with automatic schema + seed initialization.
- `RUNBOOK.md` — Operational runbook, architectural trade-offs, troubleshooting, and status notes (Task 15).

> **Note:** The ASP.NET Core Web API (`backend/`) is intentionally not included yet. Everything else (database, frontend, benchmark scripts, tenant isolation tests, and runbook) is ready to connect to it on `VITE_API_BASE_URL` (default `http://localhost:5000`).

## Quick Start

### 1. Start PostgreSQL
```bash
docker compose up -d
```
This initializes `database/001_schema.sql` and `database/002_seed.sql` automatically.

### 2. Run the Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open `http://localhost:5173`. Set `VITE_API_BASE_URL` in `frontend/.env` to match your backend API URL.

### 3. Run Python Scripts (Tasks 13 & 14)
```bash
cd scripts
cp .env.example .env
pip install -r requirements.txt

# Verify multi-tenant isolation
python test_tenant_isolation.py

# Seed 100k rows and benchmark search under concurrent inserts
python generate_data.py --rows 100000
python benchmark.py --duration 30 --readers 8 --insert-batch 500
```

## Status by Task

| Task | Status | Notes |
|---|---|---|
| Tasks 1–2 (Auth & JWT API) | Not started | Requires ASP.NET Core (.NET) backend |
| Tasks 3–10 (Search API) | Schema & SQL ready | Reference queries in `database/003_reference_queries.sql`; API not started |
| Tasks 11–12 (React + TS UI) | Done | Login, filters, multi-select education, sorting, pagination, loading/error/401/empty states, debounced location, URL query sync |
| Task 13 (Scalability) | Scripts ready | Run `generate_data.py` + `benchmark.py` and attach generated JSON reports + hardware details |
| Task 14 (Multi-Tenancy) | Schema & test ready | Shared-DB `tenant_id` discriminator + optional RLS + `test_tenant_isolation.py` |
| Task 15 (Operational Runbook) | Done | See `RUNBOOK.md` |

## Assumptions

- Users and candidates share the `candidates` table so the logged-in user can be excluded from their own search results via their JWT `sub`/`NameIdentifier` claim.
- Email uniqueness is scoped per tenant (`UNIQUE (tenant_id, email)`).
- Candidates who have never logged in have `last_login_at = NULL` and are excluded when `lastLoginFrom` or `lastLoginTo` filters are applied.
- Date range upper bounds (`createdTo`, `lastLoginTo`) are inclusive of the entire day (`< next_day 00:00 UTC`).
- Education values are sent as a comma-separated query string (`education=B.Tech,M.Tech,MBA`) to match `WHERE education IN (...)` in PostgreSQL.

## AI Usage Disclosure

- **Tools used:** Antigravity AI coding assistant (used to scaffold the PostgreSQL schema/seed/queries, React + TypeScript frontend, Python benchmark/isolation scripts, and documentation).
- **Independently reviewed, tested, and verified:**
  - Verified frontend dependencies install cleanly and Vite dev server runs at `http://localhost:5173/`.
  - Reviewed database schema, indexes, and reference SQL queries.
  - ASP.NET Core (`.NET`) backend and live PostgreSQL benchmark execution were not attempted.
