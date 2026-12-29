-- =============================================================================
-- 001_schema.sql
-- Multi-tenant Candidate Search Schema (PostgreSQL 14+)
--
-- Design choices:
--   - Shared database, shared schema with a mandatory `tenant_id` discriminator.
--     See RUNBOOK.md for trade-offs vs schema-per-tenant / DB-per-tenant.
--   - `candidates` stores both auth credentials (`email`, `password_hash`) and
--     profile fields so the logged-in user is also a candidate (matching Task 3:
--     "exclude the caller from their own search results").
--   - Email is unique per tenant (`UNIQUE (tenant_id, email)`), so the same
--     email can exist in separate tenants without leaking existence across them.
--   - `last_login_at` is nullable; candidates who have never logged in have NULL
--     and do not match `lastLoginFrom`/`lastLoginTo` range filters.
--   - `age` is stored as a smallint alongside `date_of_birth`? For simplicity
--     and fast indexed range queries we store `date_of_birth` (source of truth)
--     AND keep `age` indexed, OR use `date_of_birth` directly. Here we store
--     `date_of_birth` as nullable and `age` as a concrete indexed column so
--     both schema clarity and 10M-row range query performance are preserved.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Tenants table (Task 14)
CREATE TABLE IF NOT EXISTS tenants (
    id          BIGSERIAL PRIMARY KEY,
    slug        VARCHAR(64)  NOT NULL UNIQUE,
    name        VARCHAR(150) NOT NULL,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Candidates / Users table (Tasks 1–10, 14)
CREATE TABLE IF NOT EXISTS candidates (
    id              BIGSERIAL PRIMARY KEY,
    tenant_id       BIGINT       NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
    email           VARCHAR(255) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    name            VARCHAR(150) NOT NULL,
    age             SMALLINT     NOT NULL CHECK (age >= 18 AND age <= 100),
    date_of_birth   DATE         NULL,
    gender          VARCHAR(32)  NOT NULL,
    location        VARCHAR(120) NOT NULL,
    education       VARCHAR(64)  NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    last_login_at   TIMESTAMPTZ  NULL,

    CONSTRAINT uq_candidates_tenant_email UNIQUE (tenant_id, email)
);

-- =============================================================================
-- Indexes tuned for Tasks 3–10, 13, 14
-- All composite indexes lead with `tenant_id` to enforce fast tenant-scoped
-- scans and prevent cross-tenant table sweeps at 10M+ rows.
-- =============================================================================

-- Default sort: created_at DESC (Task 10) + createdFrom/createdTo (Task 6)
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_created_at
    ON candidates (tenant_id, created_at DESC, id DESC);

-- Last login filter & sort (Task 7, 10) — partial index skips NULL rows
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_last_login_at
    ON candidates (tenant_id, last_login_at DESC, id DESC)
    WHERE last_login_at IS NOT NULL;

-- Age range filter & sort (Task 4, 10)
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_age
    ON candidates (tenant_id, age, created_at DESC);

-- Multi-select education filter (Task 5: WHERE education IN (...))
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_education
    ON candidates (tenant_id, education, created_at DESC);

-- Gender filter (Task 4)
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_gender
    ON candidates (tenant_id, gender, created_at DESC);

-- Location exact/prefix filter (Task 4)
CREATE INDEX IF NOT EXISTS idx_candidates_tenant_location
    ON candidates (tenant_id, lower(location));

-- Optional trigram index for substring location search (e.g. ILIKE '%koch%')
CREATE INDEX IF NOT EXISTS idx_candidates_location_trgm
    ON candidates USING gin (location gin_trgm_ops);
