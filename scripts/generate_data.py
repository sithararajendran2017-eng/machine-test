"""
Staged bulk data generator for PostgreSQL (Task 13).

Uses PostgreSQL COPY so inserting 100k-10M rows stays practical on a laptop.
Example:
    python generate_data.py --rows 100000 --batch-size 50000
    python generate_data.py --rows 1000000 --batch-size 100000
"""

from __future__ import annotations

import argparse
import io
import os
import random
import time
import uuid
from datetime import datetime, timedelta, timezone

import psycopg
from dotenv import load_dotenv

FIRST_NAMES = [
    "Anjali", "Rahul", "Priya", "Arjun", "Meera", "Vikram", "Sneha",
    "Karthik", "Divya", "Sam", "Nina", "Rohan", "Ananya", "Dev",
    "Neha", "Aarav", "Kavya", "Rishi", "Pooja", "Nikhil",
]
LAST_NAMES = [
    "Nair", "Menon", "Sharma", "Das", "Iyer", "Rao", "Patel",
    "Varma", "Krishnan", "Thomas", "Mathew", "Verma", "Roy", "Kulkarni",
]
GENDERS = ["Female", "Male", "Other"]
GENDER_WEIGHTS = [0.47, 0.49, 0.04]
LOCATIONS = [
    "Kochi", "Bengaluru", "Chennai", "Hyderabad", "Pune",
    "Mumbai", "Delhi", "Trivandrum", "Kolkata", "Noida",
]
EDUCATIONS = ["B.Tech", "M.Tech", "MBA", "MCA", "PhD"]
EDU_WEIGHTS = [0.40, 0.22, 0.18, 0.15, 0.05]

# Placeholder hash so bulk generation is CPU-light; never use in real auth.
FAKE_HASH = "$2b$12$benchPlaceholderHashOnlyDoNotUseInProduction00000000000"


def ensure_tenants(conn: psycopg.Connection, tenant_ids: list[int]) -> None:
    with conn.cursor() as cur:
        for tid in tenant_ids:
            cur.execute(
                """
                INSERT INTO tenants (id, slug, name)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (tid, f"tenant-{tid}", f"Tenant {tid}"),
            )
    conn.commit()


def generate_batch_csv(
    count: int,
    tenant_ids: list[int],
    run_tag: str,
    start_idx: int,
    rng: random.Random,
    now: datetime,
) -> io.StringIO:
    buf = io.StringIO()
    for i in range(count):
        seq = start_idx + i
        tenant_id = rng.choice(tenant_ids)
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        name = f"{first} {last}"
        age = rng.randint(21, 55)
        dob = (now - timedelta(days=age * 365 + rng.randint(0, 364))).date().isoformat()
        gender = rng.choices(GENDERS, weights=GENDER_WEIGHTS, k=1)[0]
        location = rng.choice(LOCATIONS)
        education = rng.choices(EDUCATIONS, weights=EDU_WEIGHTS, k=1)[0]

        created_at = now - timedelta(days=rng.randint(0, 730), seconds=rng.randint(0, 86399))
        # ~15% never logged in (NULL last_login_at)
        if rng.random() < 0.15:
            last_login_str = r"\N"
        else:
            delta_days = rng.randint(0, max(0, (now - created_at).days))
            last_login = created_at + timedelta(days=delta_days, seconds=rng.randint(0, 3600))
            if last_login > now:
                last_login = now
            last_login_str = last_login.isoformat()

        email = f"c_{run_tag}_{seq}@t{tenant_id}.example"
        buf.write(
            f"{tenant_id}\t{email}\t{FAKE_HASH}\t{name}\t{age}\t{dob}\t"
            f"{gender}\t{location}\t{education}\t{created_at.isoformat()}\t{last_login_str}\n"
        )
    buf.seek(0)
    return buf


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Bulk-generate candidate rows using COPY.")
    parser.add_argument("--rows", type=int, default=100_000, help="Total rows to insert")
    parser.add_argument("--batch-size", type=int, default=50_000, help="Rows per COPY batch")
    parser.add_argument("--tenants", type=str, default="1,2", help="Comma-separated tenant IDs")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--dsn", type=str, default=os.getenv("DATABASE_URL"), help="PostgreSQL DSN")
    args = parser.parse_args()

    if not args.dsn:
        raise SystemExit("Missing DATABASE_URL. Pass --dsn or set it in scripts/.env.")

    tenant_ids = [int(t.strip()) for t in args.tenants.split(",") if t.strip()]
    rng = random.Random(args.seed)
    run_tag = uuid.uuid4().hex[:8]
    now = datetime.now(timezone.utc)

    print(f"Inserting {args.rows:,} rows into tenants {tenant_ids} (batch={args.batch_size:,})...")
    started = time.perf_counter()

    with psycopg.connect(args.dsn) as conn:
        ensure_tenants(conn, tenant_ids)
        inserted = 0
        with conn.cursor() as cur:
            while inserted < args.rows:
                batch = min(args.batch_size, args.rows - inserted)
                buf = generate_batch_csv(batch, tenant_ids, run_tag, inserted, rng, now)
                with cur.copy(
                    """
                    COPY candidates (
                        tenant_id, email, password_hash, name, age, date_of_birth,
                        gender, location, education, created_at, last_login_at
                    ) FROM STDIN
                    """
                ) as copy:
                    copy.write(buf.read())
                conn.commit()
                inserted += batch
                elapsed = time.perf_counter() - started
                rate = inserted / elapsed if elapsed > 0 else 0
                print(f"  {inserted:>10,} / {args.rows:,} ({rate:,.0f} rows/sec)")

        print("Running ANALYZE candidates...")
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("ANALYZE candidates;")

    total_elapsed = time.perf_counter() - started
    print(f"Done in {total_elapsed:.2f}s ({args.rows / total_elapsed:,.0f} rows/sec).")


if __name__ == "__main__":
    main()
