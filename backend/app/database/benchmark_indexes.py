
"""
WorkIndex
Module 11: Composite Index Performance Benchmark

Compare original and candidate indexes using
repeated execution and result equivalence checks.
"""

import json
import statistics
import time

from datetime import datetime
from pathlib import Path

import pandas as pd

from app.database.connection import engine
from app.database.benchmark_queries import (
    generate_fingerprint
)


# =====================================================
# CONFIGURATION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[3]

OUTPUT_DIR = (
    ROOT_DIR
    / "data"
    / "reports"
    / "performance"
    / "index_benchmark"
)

WARMUP_RUNS = 2
BENCHMARK_RUNS = 10


# =====================================================
# REPRESENTATIVE QUERIES
# =====================================================

TEST_QUERIES = {
    "IDX01": {
        "name": "Role + Fresher Filtering",
        "sql": """
            SELECT
                job_id,
                job_title,
                company_id,
                role_id
            FROM job_postings
            WHERE role_id = 2
            AND is_fresher_friendly = 1
            ORDER BY job_id
            LIMIT 25
        """
    },

    "IDX02": {
        "name": "Location + Role + Fresher Filtering",
        "sql": """
            SELECT
                j.job_id,
                j.job_title,
                j.company_id,
                j.role_id
            FROM job_postings j
            JOIN locations l
                ON j.location_id = l.location_id
            WHERE l.city_name = 'Mumbai'
            AND j.role_id = 2
            AND j.is_fresher_friendly = 1
            ORDER BY j.job_id
            LIMIT 25
        """
    },

    "IDX03": {
        "name": "Remote + Fresher Filtering",
        "sql": """
            SELECT
                job_id,
                job_title,
                role_id,
                company_id
            FROM job_postings
            WHERE is_fresher_friendly = 1
            AND work_mode = 'Remote'
            ORDER BY job_id
            LIMIT 25
        """
    }
}


# =====================================================
# INDEX CONFIGURATION
# =====================================================

def configure_indexes(connection, enabled):

    mode = "on" if enabled else "off"

    connection.exec_driver_sql(
        f"SET SESSION optimizer_switch = "
        f"'use_invisible_indexes={mode}'"
    )

    optimizer_switch = connection.exec_driver_sql(
        "SELECT @@SESSION.optimizer_switch"
    ).scalar_one()

    expected = f"use_invisible_indexes={mode}"

    if expected not in optimizer_switch:
        raise RuntimeError(
            f"Failed to configure indexes: {mode}"
        )


# =====================================================
# QUERY EXECUTION
# =====================================================

def execute_query(connection, sql):

    start = time.perf_counter()

    result = connection.exec_driver_sql(
        sql,
        execution_options={"no_parameters": True}
    )

    columns = list(result.keys())

    rows = result.fetchall()

    elapsed_ms = (
        time.perf_counter() - start
    ) * 1000

    result.close()

    fingerprint = generate_fingerprint(
        columns,
        rows
    )

    return {
        "elapsed_ms": elapsed_ms,
        "row_count": len(rows),
        "fingerprint": fingerprint,
        "job_ids": [row[0] for row in rows]
    }


# =====================================================
# PERFORMANCE SUMMARY
# =====================================================

def summarize_runs(runs):

    timings = [
        run["elapsed_ms"]
        for run in runs
    ]

    return {
        "minimum_ms": round(min(timings), 6),
        "maximum_ms": round(max(timings), 6),
        "mean_ms": round(
            statistics.mean(timings), 6
        ),
        "median_ms": round(
            statistics.median(timings), 6
        ),
        "std_dev_ms": round(
            statistics.pstdev(timings), 6
        ),
        "row_count": runs[0]["row_count"],
        "fingerprint": runs[0]["fingerprint"]
    }


# =====================================================
# EXECUTION PLAN COLLECTION
# =====================================================

def save_execution_plan(
    connection,
    query_id,
    mode,
    sql
):

    result = connection.exec_driver_sql(
        "EXPLAIN FORMAT=JSON " + sql,
        execution_options={"no_parameters": True}
    )

    plan = result.scalar_one()

    result.close()

    if isinstance(plan, str):
        plan = json.loads(plan)

    plan_path = (
        OUTPUT_DIR
        / f"{query_id}_{mode}_plan.json"
    )

    plan_path.write_text(
        json.dumps(plan, indent=4, default=str),
        encoding="utf-8"
    )


# =====================================================
# INDIVIDUAL INDEX TEST
# =====================================================

def benchmark_index(connection, query_id, query):

    sql = query["sql"]

    print("\n" + "=" * 70)
    print(f"{query_id}: {query['name']}")
    print("=" * 70)

    results = {
        "original": [],
        "composite": []
    }

    # Warm up both configurations.

    for mode, enabled in [
        ("original", False),
        ("composite", True)
    ]:

        configure_indexes(connection, enabled)

        for _ in range(WARMUP_RUNS):
            execute_query(connection, sql)

        save_execution_plan(
            connection,
            query_id,
            mode,
            sql
        )

    # Alternate execution order to reduce
    # systematic warm-cache and order bias.

    for run in range(BENCHMARK_RUNS):

        configurations = [
            ("original", False),
            ("composite", True)
        ]

        if run % 2 == 1:
            configurations.reverse()

        for mode, enabled in configurations:

            configure_indexes(
                connection,
                enabled
            )

            result = execute_query(
                connection,
                sql
            )

            results[mode].append(result)

            print(
                f"Run {run + 1:02d} | "
                f"{mode:10s} | "
                f"{result['elapsed_ms']:.4f} ms | "
                f"Rows: {result['row_count']}"
            )

    original = summarize_runs(
        results["original"]
    )

    composite = summarize_runs(
        results["composite"]
    )

    all_runs = (
        results["original"]
        + results["composite"]
    )

    fingerprints = {
        run["fingerprint"]
        for run in all_runs
    }

    row_counts = {
        run["row_count"]
        for run in all_runs
    }

    ordered_ids = {
        tuple(run["job_ids"])
        for run in all_runs
    }

    equivalent = (
        len(fingerprints) == 1
        and row_counts == {25}
        and len(ordered_ids) == 1
    )

    original_ms = statistics.median(
        run["elapsed_ms"]
        for run in results["original"]
    )

    composite_ms = statistics.median(
        run["elapsed_ms"]
        for run in results["composite"]
    )

    improvement = (
        (original_ms - composite_ms)
        / original_ms
    ) * 100

    speedup = original_ms / composite_ms

    summary = {
        "query_id": query_id,
        "query_name": query["name"],
        "original_median_ms": original["median_ms"],
        "composite_median_ms": composite["median_ms"],
        "original_minimum_ms": original["minimum_ms"],
        "composite_minimum_ms": composite["minimum_ms"],
        "original_maximum_ms": original["maximum_ms"],
        "composite_maximum_ms": composite["maximum_ms"],
        "original_std_dev_ms": original["std_dev_ms"],
        "composite_std_dev_ms": composite["std_dev_ms"],
        "improvement_percent": round(improvement, 2),
        "speedup_factor": round(speedup, 2),
        "row_count": original["row_count"],
        "result_equivalence": (
            "PASS" if equivalent else "FAIL"
        )
    }

    print("\nOriginal median:", original_ms, "ms")
    print("Composite median:", composite_ms, "ms")
    print(f"Improvement: {improvement:.2f}%")
    print(f"Speedup: {speedup:.2f}x")
    print(
        "Result equivalence:",
        summary["result_equivalence"]
    )

    return summary, results


# =====================================================
# MAIN BENCHMARK ENGINE
# =====================================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    summaries = []
    raw_results = {}

    print("=" * 80)
    print("WORKINDEX")
    print("COMPOSITE INDEX BENCHMARK ENGINE")
    print("=" * 80)

    try:

        with engine.connect() as connection:

            metadata = dict(
                connection.exec_driver_sql(
                    """
                    SELECT
                        VERSION() AS mysql_version,
                        DATABASE() AS database_name,
                        CURRENT_USER() AS database_user
                    """
                ).mappings().one()
            )

            original_optimizer_switch = (
                connection.exec_driver_sql(
                    "SELECT @@SESSION.optimizer_switch"
                ).scalar_one()
            )

            connection.rollback()

            connection.exec_driver_sql(
                "START TRANSACTION READ ONLY"
            )

            try:

                metadata["job_postings"] = (
                    connection.exec_driver_sql(
                        "SELECT COUNT(*) FROM job_postings"
                    ).scalar_one()
                )

                metadata["job_skills"] = (
                    connection.exec_driver_sql(
                        "SELECT COUNT(*) FROM job_skills"
                    ).scalar_one()
                )

                for query_id, query in TEST_QUERIES.items():

                    summary, runs = benchmark_index(
                        connection,
                        query_id,
                        query
                    )

                    summaries.append(summary)
                    raw_results[query_id] = runs

            finally:

                connection.rollback()

                connection.exec_driver_sql(
                    "SET SESSION optimizer_switch = %s",
                    (original_optimizer_switch,)
                )

                connection.rollback()

        df = pd.DataFrame(summaries)

        csv_path = (
            OUTPUT_DIR
            / "index_benchmark_summary.csv"
        )

        json_path = (
            OUTPUT_DIR
            / "index_benchmark_report.json"
        )

        df.to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig"
        )

        report = {
            "project": "WorkIndex",
            "generated_at": datetime.now().isoformat(),
            "database_metadata": metadata,
            "warmup_runs": WARMUP_RUNS,
            "measured_runs": BENCHMARK_RUNS,
            "total_measured_executions": (
                len(TEST_QUERIES)
                * BENCHMARK_RUNS
                * 2
            ),
            "summary": summaries,
            "raw_results": raw_results
        }

        json_path.write_text(
            json.dumps(
                report,
                indent=4,
                default=str
            ),
            encoding="utf-8"
        )

        print("\n" + "=" * 80)
        print("COMPOSITE INDEX BENCHMARK SUMMARY")
        print("=" * 80)

        display_columns = [
            "query_id",
            "query_name",
            "original_median_ms",
            "composite_median_ms",
            "improvement_percent",
            "speedup_factor",
            "result_equivalence"
        ]

        print(
            df[display_columns].to_string(
                index=False
            )
        )

        passed = all(
            row["result_equivalence"] == "PASS"
            for row in summaries
        )

        print("\nTotal tests:", len(summaries))

        print(
            "Equivalent results:",
            sum(
                row["result_equivalence"] == "PASS"
                for row in summaries
            )
        )

        print("\nReports saved:")
        print(csv_path)
        print(json_path)

        if passed:
            print(
                "\nINDEX BENCHMARK COMPLETED SUCCESSFULLY"
            )
        else:
            print(
                "\nRESULT EQUIVALENCE FAILED"
            )
            raise SystemExit(1)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
