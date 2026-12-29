-- =============================================================================
-- 002_seed.sql
-- Seed data with 2 tenants and diverse candidate profiles for testing
-- Tasks 3–12 and Task 14 (multi-tenant isolation).
--
-- Note: password_hash values below are placeholder BCrypt hashes for the demo
-- password "Password@123" so no plain-text passwords are stored. When wiring
-- up the ASP.NET Core backend, generate hashes with BCrypt/PBKDF2/Argon2.
-- =============================================================================

INSERT INTO tenants (id, slug, name)
VALUES
    (1, 'acme', 'Acme Hiring'),
    (2, 'globex', 'Globex Talent')
ON CONFLICT (slug) DO NOTHING;

-- Keep sequence aligned with explicit IDs
SELECT setval(pg_get_serial_sequence('tenants', 'id'), COALESCE((SELECT MAX(id) FROM tenants), 1));

INSERT INTO candidates (
    tenant_id, email, password_hash, name, age, date_of_birth,
    gender, location, education, created_at, last_login_at
)
VALUES
    -- Tenant 1: Acme Hiring (10 candidates)
    (1, 'anjali@acme.example',  '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000001', 'Anjali Nair',    28, '1998-05-14', 'Female', 'Kochi',      'M.Tech', '2026-09-10 09:00:00+00', '2026-09-21 11:30:00+00'),
    (1, 'rahul@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000002', 'Rahul Menon',    30, '1996-02-20', 'Male',   'Kochi',      'MBA',    '2026-09-08 14:15:00+00', '2026-09-20 08:45:00+00'),
    (1, 'priya@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000003', 'Priya Sharma',   25, '2001-08-03', 'Female', 'Bengaluru',  'B.Tech', '2026-09-12 10:20:00+00', '2026-09-22 16:00:00+00'),
    (1, 'arjun@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000004', 'Arjun Das',      32, '1994-11-11', 'Male',   'Chennai',    'MCA',    '2026-09-01 07:30:00+00', '2026-09-15 12:10:00+00'),
    (1, 'meera@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000005', 'Meera Iyer',     27, '1999-03-25', 'Female', 'Hyderabad',  'PhD',    '2026-09-18 13:00:00+00', NULL),
    (1, 'vikram@acme.example',  '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000006', 'Vikram Rao',     35, '1991-07-09', 'Male',   'Pune',       'M.Tech', '2026-08-25 06:40:00+00', '2026-09-05 18:20:00+00'),
    (1, 'sneha@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000007', 'Sneha Patel',    24, '2002-01-17', 'Female', 'Kochi',      'B.Tech', '2026-09-22 09:50:00+00', NULL),
    (1, 'karthik@acme.example', '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000008', 'Karthik Varma',  29, '1997-09-28', 'Male',   'Trivandrum', 'MBA',    '2026-09-14 15:10:00+00', '2026-09-19 10:05:00+00'),
    (1, 'divya@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000009', 'Divya Krishnan', 31, '1995-04-02', 'Female', 'Bengaluru',  'MCA',    '2026-09-03 11:00:00+00', '2026-09-18 14:40:00+00'),
    (1, 'sam@acme.example',     '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000010', 'Sam Thomas',     26, '2000-12-19', 'Other',  'Mumbai',     'B.Tech', '2026-09-16 08:15:00+00', '2026-09-21 19:55:00+00'),

    -- Tenant 2: Globex Talent (5 candidates — must NEVER appear in Tenant 1 searches)
    (2, 'nina@globex.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000011', 'Nina Mathew',   29, '1997-06-15', 'Female', 'Kochi',      'M.Tech', '2026-09-11 09:00:00+00', '2026-09-21 10:00:00+00'),
    (2, 'rohan@globex.example',  '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000012', 'Rohan Verma',   33, '1993-10-08', 'Male',   'Delhi',      'MBA',    '2026-09-09 11:30:00+00', '2026-09-20 15:30:00+00'),
    (2, 'ananya@globex.example', '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000013', 'Ananya Roy',    26, '2000-02-27', 'Female', 'Kolkata',    'B.Tech', '2026-09-15 14:45:00+00', NULL),
    (2, 'dev@globex.example',    '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000014', 'Dev Kulkarni',  30, '1996-08-19', 'Male',   'Pune',       'PhD',    '2026-09-02 08:00:00+00', '2026-09-17 09:15:00+00'),
    (2, 'anjali@acme.example',   '$2b$12$demoHashPlaceholderNotForProdUseOnly00000000000000000015', 'Anjali G.',     27, '1999-11-30', 'Female', 'Kochi',      'MCA',    '2026-09-13 12:00:00+00', '2026-09-22 07:25:00+00')
ON CONFLICT (tenant_id, email) DO NOTHING;
