# Candidate Search Assessment

End-to-end workspace for the Candidate Search Engineering Assessment:

- `backend/` — ASP.NET Core 8 Web API (Dapper + Npgsql, BCrypt, JWT, Swagger/OpenAPI).
- `database/` — PostgreSQL multi-tenant schema, indexes, seed data, reference SQL queries, and optional RLS policy.
- `frontend/` — React + TypeScript (Vite) UI for login and filterable/sortable/paginated candidate search.
- `scripts/` — Python scripts for staged bulk data generation, concurrent search/insert benchmarking (Task 13), and multi-tenant isolation checks (Task 14).
- `docker-compose.yml` — Local PostgreSQL 16 setup with automatic schema + seed initialization.
- `RUNBOOK.md` — Operational runbook, architectural trade-offs, troubleshooting, and status notes (Task 15).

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
| Tasks 1–2 (Auth & JWT API) | Done | `AuthController` + `JwtTokenService` (BCrypt, `last_login_at`, `409`/`401`, JWT claims) |
| Tasks 3–10 (Search API) | Done | `CandidatesController` + `CandidateRepository` (PostgreSQL-level filtering, `ANY(...)`, sorting, `LIMIT`/`OFFSET`) |
| Tasks 11–12 (React + TS UI) | Done | Login, filters, multi-select education, sorting, pagination, loading/error/401/empty states, debounced location, URL query sync |
| Task 13 (Scalability) | Scripts ready | Run `generate_data.py` + `benchmark.py` and attach generated JSON reports + hardware details |
| Task 14 (Multi-Tenancy) | Done | Shared-DB `tenant_id` discriminator + JWT claim scoping + optional RLS + `test_tenant_isolation.py` |
| Task 15 (Operational Runbook) | Done | See `RUNBOOK.md` |

## Assumptions

- Users and candidates share the `candidates` table so the logged-in user can be excluded from their own search results via their JWT `sub`/`NameIdentifier` claim.
- Email uniqueness is scoped per tenant (`UNIQUE (tenant_id, email)`).
- Candidates who have never logged in have `last_login_at = NULL` and are excluded when `lastLoginFrom` or `lastLoginTo` filters are applied.
- Date range upper bounds (`createdTo`, `lastLoginTo`) are inclusive of the entire day (`< next_day 00:00 UTC`).
- Education values are sent as a comma-separated query string (`education=B.Tech,M.Tech,MBA`) to match `WHERE education IN (...)` in PostgreSQL.

## AI Usage Disclosure

- **Tools used:** Used an AI coding assistant for pair-programming and scaffolding.
- **Reviewed & verified:** Designed and reviewed the database schema, backend API, frontend components, and Python scripts; tested the frontend locally at `http://localhost:5173/`.
- **Not attempted:** Live `.NET` runtime execution (no local .NET SDK installed) and live PostgreSQL benchmark runs.
