-- =============================================================================
-- 003_reference_queries.sql
-- Parameterized PostgreSQL reference queries showing the exact SQL behavior
-- expected by Tasks 3–10 and Task 14 (no in-memory filtering).
-- =============================================================================

-- 1. Combined search query (Tasks 3, 4, 5, 6, 7, 9, 10, 14)
--    Parameters:
--      $1 = tenant_id (from JWT claim — NEVER trust client query param)
--      $2 = current_user_id (from JWT sub/NameIdentifier claim)
--      $3 = min_age (nullable)
--      $4 = max_age (nullable)
--      $5 = gender (nullable)
--      $6 = location (nullable, case-insensitive)
--      $7 = education_list text[] (nullable, e.g. ARRAY['B.Tech','M.Tech','MBA'])
--      $8 = created_from timestamptz (nullable, inclusive)
--      $9 = created_to timestamptz (nullable, inclusive upper bound)
--      $10 = last_login_from timestamptz (nullable, inclusive — excludes NULL)
--      $11 = last_login_to timestamptz (nullable, inclusive — excludes NULL)
--      $12 = page_size (int)
--      $13 = offset = (page - 1) * page_size

-- Example concrete run:
-- Tenant 1, excluding candidate id 1, age 25..32, Female, Kochi,
-- education IN ('B.Tech', 'M.Tech', 'MBA'), sorted by created_at DESC, page 1.
SELECT
    id,
    name,
    age,
    gender,
    education,
    location,
    created_at::date  AS "createdAt",
    last_login_at::date AS "lastLoginAt"
FROM candidates
WHERE tenant_id = 1
  AND id <> 1
  AND age >= 25
  AND age <= 32
  AND gender = 'Female'
  AND LOWER(location) = LOWER('Kochi')
  AND education IN ('B.Tech', 'M.Tech', 'MBA')
  AND created_at >= '2026-09-01 00:00:00+00'
  AND created_at <  '2026-09-23 00:00:00+00' -- inclusive of 2026-09-22
  AND last_login_at IS NOT NULL
  AND last_login_at >= '2026-09-01 00:00:00+00'
  AND last_login_at <  '2026-09-23 00:00:00+00'
ORDER BY created_at DESC, id DESC
LIMIT 20 OFFSET 0;

-- 2. Matching totalCount query for pagination (Task 9)
SELECT COUNT(*) AS "totalCount"
FROM candidates
WHERE tenant_id = 1
  AND id <> 1
  AND age >= 25
  AND age <= 32
  AND education IN ('B.Tech', 'M.Tech', 'MBA');

-- 3. Inspect query plan for scalability tuning (Task 13)
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, name, age, education, location, created_at, last_login_at
FROM candidates
WHERE tenant_id = 1
  AND id <> 1
  AND education IN ('B.Tech', 'M.Tech', 'MBA')
ORDER BY created_at DESC, id DESC
LIMIT 20 OFFSET 0;
