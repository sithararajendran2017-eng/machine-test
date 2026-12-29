-- =============================================================================
-- 004_rls_optional.sql
-- Optional defense-in-depth: PostgreSQL Row-Level Security (RLS) for Task 14.
--
-- Not run automatically by docker-compose so manual psql inspection as the
-- `postgres` superuser remains easy. Apply this when running the API under a
-- dedicated non-superuser role (`app_user`).
--
-- Usage per request / transaction:
--   SET LOCAL app.current_tenant_id = '1';
-- =============================================================================

ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_policy ON candidates;

CREATE POLICY tenant_isolation_policy ON candidates
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::BIGINT)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::BIGINT);
