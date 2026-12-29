"""
Concurrent search + insert benchmark for PostgreSQL (Task 13).

Runs multiple search scenarios across worker threads while a background thread
continuously inserts new candidate rows into the database.

Example:
    python benchmark.py --duration 30 --readers 8 --insert-batch 500
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import random
import statistics
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv

SCENARIOS = {
    "default_page1": (
        """
        SELECT id, name, age, education, location, created_at, last_login_at
        FROM candidates
        WHERE tenant_id = %s AND id <> %s
        ORDER BY created_at DESC, id DESC
        LIMIT 20 OFFSET 0
        """,
        lambda tid, uid: (tid, uid),
    ),
    "age_gender_location": (
        """
        SELECT id, name, age, education, location, created_at, last_login_at
        FROM candidates
        WHERE tenant_id = %s AND id <> %s
          AND age BETWEEN 25 AND 32
          AND gender = 'Female'
          AND LOWER(location) = LOWER('Kochi')
        ORDER BY created_at DESC, id DESC
        LIMIT 20 OFFSET 0
        """,
        lambda tid, uid: (tid, uid),
    ),
    "education_multi_select": (
        """
        SELECT id, name, age, education, location, created_at, last_login_at
        FROM candidates
        WHERE tenant_id = %s AND id <> %s
          AND education IN ('B.Tech', 'M.Tech', 'MBA')
        ORDER BY created_at DESC, id DESC
        LIMIT 20 OFFSET 0
        """,
        lambda tid, uid: (tid, uid),
    ),
    "last_login_range_sorted": (
        """
        SELECT id, name, age, education, location, created_at, last_login_at
        FROM candidates
        WHERE tenant_id = %s AND id <> %s
          AND last_login_at IS NOT NULL
          AND last_login_at >= %s
        ORDER BY last_login_at DESC, id DESC
        LIMIT 20 OFFSET 40
        """,
        lambda tid, uid: (tid, uid, datetime.now(timezone.utc) - timedelta(days=90)),
    ),
    "filtered_count": (
        """
        SELECT COUNT(*)
        FROM candidates
        WHERE tenant_id = %s AND id <> %s
          AND education IN ('B.Tech', 'M.Tech', 'MBA')
          AND age BETWEEN 25 AND 35
        """,
        lambda tid, uid: (tid, uid),
    ),
}

FAKE_HASH = "$2b$12$benchPlaceholderHashOnlyDoNotUseInProduction00000000000"


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(round((p / 100.0) * (len(ordered) - 1))))
    return ordered[idx]


def writer_loop(
    dsn: str,
    batch_size: int,
    stop_event: threading.Event,
    tenant_ids: list[int],
    stats: dict,
) -> None:
    rng = random.Random(999)
    tag = uuid.uuid4().hex[:6]
    seq = 0
    errors = 0
    inserted = 0
    started = time.perf_counter()

    try:
        with psycopg.connect(dsn) as conn:
            with conn.cursor() as cur:
                while not stop_event.is_set():
                    now = datetime.now(timezone.utc)
                    rows = []
                    for _ in range(batch_size):
                        seq += 1
                        tid = rng.choice(tenant_ids)
                        rows.append(
                            (
                                tid,
                                f"live_{tag}_{seq}@t{tid}.example",
                                FAKE_HASH,
                                f"Live User {seq}",
                                rng.randint(22, 45),
                                rng.choice(["Female", "Male", "Other"]),
                                rng.choice(["Kochi", "Bengaluru", "Chennai", "Pune"]),
                                rng.choice(["B.Tech", "M.Tech", "MBA", "MCA", "PhD"]),
                                now,
                                now if rng.random() > 0.15 else None,
                            )
                        )
                    try:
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
                        inserted += len(rows)
                    except Exception:
                        conn.rollback()
                        errors += 1
    except Exception:
        errors += 1

    elapsed = max(0.001, time.perf_counter() - started)
    stats["inserted"] = inserted
    stats["insert_errors"] = errors
    stats["insert_rate_per_sec"] = round(inserted / elapsed, 2)


def reader_loop(
    dsn: str,
    stop_event: threading.Event,
    tenant_ids: list[int],
    worker_id: int,
) -> tuple[dict[str, list[float]], int]:
    rng = random.Random(1000 + worker_id)
    latencies: dict[str, list[float]] = {name: [] for name in SCENARIOS}
    errors = 0
    scenario_names = list(SCENARIOS.keys())

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            while not stop_event.is_set():
                name = rng.choice(scenario_names)
                sql, param_fn = SCENARIOS[name]
                tid = rng.choice(tenant_ids)
                uid = rng.randint(1, 50)
                t0 = time.perf_counter()
                try:
                    cur.execute(sql, param_fn(tid, uid))
                    cur.fetchall()
                    latencies[name].append((time.perf_counter() - t0) * 1000.0)
                except Exception:
                    conn.rollback()
                    errors += 1

    return latencies, errors


def collect_env_info(dsn: str) -> dict:
    info = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count(),
    }
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            info["postgres_version"] = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM candidates;")
            info["total_candidates_before"] = cur.fetchone()[0]
    return info


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Benchmark search during concurrent inserts.")
    parser.add_argument("--duration", type=int, default=30, help="Benchmark duration in seconds")
    parser.add_argument("--readers", type=int, default=8, help="Concurrent search threads")
    parser.add_argument("--insert-batch", type=int, default=500, help="Rows per concurrent insert batch")
    parser.add_argument("--no-writer", action="store_true", help="Disable concurrent inserts")
    parser.add_argument("--tenants", type=str, default="1,2", help="Comma-separated tenant IDs")
    parser.add_argument("--dsn", type=str, default=os.getenv("DATABASE_URL"), help="PostgreSQL DSN")
    args = parser.parse_args()

    if not args.dsn:
        raise SystemExit("Missing DATABASE_URL. Pass --dsn or set it in scripts/.env.")

    tenant_ids = [int(t.strip()) for t in args.tenants.split(",") if t.strip()]
    env = collect_env_info(args.dsn)

    print(f"Starting benchmark: {args.duration}s, {args.readers} readers, rows before={env['total_candidates_before']:,}")
    stop_event = threading.Event()
    writer_stats: dict = {"inserted": 0, "insert_errors": 0, "insert_rate_per_sec": 0.0}
    writer_thread = None

    started = time.perf_counter()
    if not args.no_writer:
        writer_thread = threading.Thread(
            target=writer_loop,
            args=(args.dsn, args.insert_batch, stop_event, tenant_ids, writer_stats),
            daemon=True,
        )
        writer_thread.start()

    with ThreadPoolExecutor(max_workers=args.readers) as pool:
        futures = [
            pool.submit(reader_loop, args.dsn, stop_event, tenant_ids, i)
            for i in range(args.readers)
        ]
        time.sleep(args.duration)
        stop_event.set()
        results = [f.result() for f in futures]

    if writer_thread:
        writer_thread.join(timeout=10)

    elapsed = time.perf_counter() - started
    merged: dict[str, list[float]] = {name: [] for name in SCENARIOS}
    total_read_errors = 0
    for lat_map, err_count in results:
        total_read_errors += err_count
        for name, vals in lat_map.items():
            merged[name].extend(vals)

    all_latencies = [v for vals in merged.values() for v in vals]
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": env,
        "config": {
            "duration_sec": args.duration,
            "readers": args.readers,
            "concurrent_inserts": not args.no_writer,
            "insert_batch": args.insert_batch,
        },
        "overall": {
            "total_search_requests": len(all_latencies),
            "requests_per_sec": round(len(all_latencies) / elapsed, 2),
            "avg_ms": round(statistics.mean(all_latencies), 2) if all_latencies else 0.0,
            "p95_ms": round(percentile(all_latencies, 95), 2),
            "read_errors": total_read_errors,
            **writer_stats,
        },
        "scenarios": {
            name: {
                "count": len(vals),
                "avg_ms": round(statistics.mean(vals), 2) if vals else 0.0,
                "p95_ms": round(percentile(vals, 95), 2),
            }
            for name, vals in merged.items()
        },
    }

    report_dir = Path(__file__).parent / "reports"
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / f"bench_{int(time.time())}.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== Benchmark Summary ===")
    print(f"Total requests : {summary['overall']['total_search_requests']:,} ({summary['overall']['requests_per_sec']} req/s)")
    print(f"Latency        : avg={summary['overall']['avg_ms']} ms | p95={summary['overall']['p95_ms']} ms")
    print(f"Inserts        : {summary['overall']['inserted']:,} ({summary['overall']['insert_rate_per_sec']} rows/s)")
    print(f"Errors         : read={total_read_errors}, insert={summary['overall']['insert_errors']}")
    for name, s in summary["scenarios"].items():
        print(f"  - {name:<24} count={s['count']:>6} avg={s['avg_ms']:>6} ms p95={s['p95_ms']:>6} ms")
    print(f"Saved report   : {report_path}")


if __name__ == "__main__":
    main()
