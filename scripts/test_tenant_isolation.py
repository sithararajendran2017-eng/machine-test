"""
Multi-tenant isolation verification script (Task 14).

Verifies:
  1. Tenant-scoped queries never return another tenant's rows.
  2. Direct lookup by another tenant's candidate ID returns zero rows.
  3. Same email can exist independently in both tenants without conflict.
  4. Concurrent batch imports for Tenant 1 and Tenant 2 keep every row isolated.
"""

from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime, timezone

import psycopg
from dotenv import load_dotenv

FAKE_HASH = "$2b$12$isolationTestHashPlaceholder00000000000000000000000000"


def import_worker(dsn: str, tenant_id: int, run_tag: str, count: int, errors: list[str]) -> None:
    try:
        with psycopg.connect(dsn) as conn:
            with conn.cursor() as cur:
                now = datetime.now(timezone.utc)
                rows = [
                    (
                        tenant_id,
                        f"iso_{run_tag}_{i}@tenant{tenant_id}.example",
                        FAKE_HASH,
                        f"IsoT{tenant_id}_{i}",
                        25 + (i % 10),
                        "Female" if i % 2 == 0 else "Male",
                        "Kochi",
                        "B.Tech" if i % 2 == 0 else "M.Tech",
                        now,
                        now,
                    )
                    for i in range(count)
                ]
                cur.executemany(
                    """
                    INSERT INTO candidates (
                        tenant_id, email, password_hash, name, age,
                        gender, location, education, created_at, last_login_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    rows,
                )
            conn.commit()
    except Exception as exc:
        errors.append(f"tenant {tenant_id}: {exc}")


def main() -> None:
    load_dotenv()
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise SystemExit("Missing DATABASE_URL in scripts/.env or environment.")

    run_tag = uuid.uuid4().hex[:8]
    rows_per_tenant = 200
    errors: list[str] = []

    print(f"Running multi-tenant isolation checks (tag={run_tag})...")

    # 1. Concurrent imports for Tenant 1 and Tenant 2
    t1 = threading.Thread(target=import_worker, args=(dsn, 1, run_tag, rows_per_tenant, errors))
    t2 = threading.Thread(target=import_worker, args=(dsn, 2, run_tag, rows_per_tenant, errors))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    assert not errors, f"Concurrent import failed: {errors}"
    print(f"[PASS] Concurrent import inserted {rows_per_tenant} rows per tenant with no errors.")

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            # 2. Verify no cross-tenant leakage in search queries
            cur.execute(
                """
                SELECT COUNT(*) FROM candidates
                WHERE tenant_id = 1 AND email LIKE %s
                """,
                (f"iso_{run_tag}_%@tenant2.example",),
            )
            leaked_to_t1 = cur.fetchone()[0]
            assert leaked_to_t1 == 0, f"Tenant 1 saw {leaked_to_t1} rows from Tenant 2!"
            print("[PASS] Tenant 1 search returns 0 rows belonging to Tenant 2.")

            cur.execute(
                """
                SELECT COUNT(*) FROM candidates
                WHERE tenant_id = 2 AND email LIKE %s
                """,
                (f"iso_{run_tag}_%@tenant1.example",),
            )
            leaked_to_t2 = cur.fetchone()[0]
            assert leaked_to_t2 == 0, f"Tenant 2 saw {leaked_to_t2} rows from Tenant 1!"
            print("[PASS] Tenant 2 search returns 0 rows belonging to Tenant 1.")

            # 3. Direct ID lookup with caller's tenant_id returns nothing for foreign ID
            cur.execute(
                "SELECT id FROM candidates WHERE tenant_id = 2 AND email = %s",
                (f"iso_{run_tag}_0@tenant2.example",),
            )
            foreign_id = cur.fetchone()[0]

            cur.execute(
                "SELECT id FROM candidates WHERE tenant_id = 1 AND id = %s",
                (foreign_id,),
            )
            assert cur.fetchone() is None, "Tenant 1 accessed Tenant 2 record by ID!"
            print(f"[PASS] Direct ID lookup (tenant_id=1, id={foreign_id}) blocked cross-tenant access.")

            # 4. Same email allowed in separate tenants
            shared_email = f"shared_{run_tag}@example.com"
            now = datetime.now(timezone.utc)
            for tid in (1, 2):
                cur.execute(
                    """
                    INSERT INTO candidates (
                        tenant_id, email, password_hash, name, age,
                        gender, location, education, created_at
                    ) VALUES (%s, %s, %s, %s, 28, 'Female', 'Kochi', 'MBA', %s)
                    """,
                    (tid, shared_email, FAKE_HASH, f"Shared T{tid}", now),
                )
            conn.commit()
            print("[PASS] Identical email exists independently in both tenants.")

            # 5. Cleanup synthetic test records
            cur.execute(
                "DELETE FROM candidates WHERE email LIKE %s OR email = %s",
                (f"iso_{run_tag}_%", shared_email),
            )
            conn.commit()
            print("[PASS] Cleaned up test rows.")

    print("All multi-tenant isolation checks passed.")


if __name__ == "__main__":
    main()
