
"""
WorkIndex
Module 11: SQL Performance Engineering

Automated SQL query benchmarking and
result equivalence verification.
"""

import argparse
import hashlib
import json
import re
import statistics
import time

from datetime import datetime
from pathlib import Path

import pandas as pd

from app.database.connection import engine


# =====================================================
# CONFIGURATION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[3]

SQL_FILE = ROOT_DIR / "sql" / "analysis_queries.sql"

REPORT_DIR = (
    ROOT_DIR / "data" / "reports" / "performance"
)

WARMUP_RUNS = 1

BENCHMARK_RUNS = 3


TARGET_QUERIES = {
    10: "Dashboard KPIs",
    19: "Role Intelligence KPIs",
    34: "Role-wise Skill Ranking",
    37: "Transferable Skills",
    60: "Location Skill Ranking",
    71: "Company Skill Ranking",
    84: "Overall Skill Pairs",
    88: "Role-wise Skill Pairs",
    90: "Skill Association Lift",
    91: "Skill Pair Salary Analysis",
    92: "Three-skill Combinations",
    93: "Skill Combination KPIs",
    100: "Personalized Skill Matching",
    102: "Automated Business Insights",
}


# =====================================================
# SQL QUERY EXTRACTION
# =====================================================

def load_queries(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"SQL file not found: {file_path}"
        )

    content = file_path.read_text(
        encoding="utf-8-sig"
    )

    pattern = re.compile(
        r"^\s*--\s*QUERY\s+(\d+)\s*:.*$",
        re.MULTILINE | re.IGNORECASE
    )

    matches = list(pattern.finditer(content))

    queries = {}

    for index, match in enumerate(matches):

        query_id = int(match.group(1))

        start = match.end()

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(content)
        )

        query_block = content[start:end]

        # Remove standalone SQL comments.
        sql_lines = [
            line
            for line in query_block.splitlines()
            if not line.strip().startswith("--")
        ]

        sql = "\n".join(sql_lines).strip()

        sql = sql.rstrip(";").strip()

        if not sql:
            continue

        if query_id in queries:
            raise ValueError(
                f"Duplicate query ID: {query_id}"
            )

        queries[query_id] = sql

    return queries


# =====================================================
# READ-ONLY QUERY VALIDATION
# =====================================================

def validate_query(query_id, sql):

    normalized = sql.strip().upper()

    if not normalized.startswith(
        ("SELECT", "WITH")
    ):
        raise ValueError(
            f"Query {query_id} is not a SELECT query."
        )

    # Selected queries contain one statement each.
    if ";" in sql:
        raise ValueError(
            f"Multiple statements detected "
            f"in Query {query_id}."
        )


# =====================================================
# RESULT FINGERPRINT
# =====================================================

def generate_fingerprint(columns, rows):

    serialized_rows = [
        json.dumps(
            list(row),
            default=str,
            ensure_ascii=False,
            separators=(",", ":")
        )
        for row in rows
    ]

    # Sort rows to compare result content
    # independently of presentation order.
    serialized_rows.sort()

    payload = {
        "columns": list(columns),
        "rows": serialized_rows
    }

    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


# =====================================================
# EXECUTION FUNCTION
# =====================================================

def execute_query(connection, sql):

    start_time = time.perf_counter()

    result = connection.exec_driver_sql(
        sql,
        execution_options={"no_parameters": True}
    )

    columns = list(result.keys())

    rows = result.fetchall()

    elapsed_ms = (
        time.perf_counter() - start_time
    ) * 1000

    result.close()

    fingerprint = generate_fingerprint(
        columns,
        rows
    )

    return {
        "elapsed_ms": elapsed_ms,
        "row_count": len(rows),
        "fingerprint": fingerprint
    }


# =====================================================
# EXECUTION PLAN COLLECTION
# =====================================================

def collect_execution_plan(
    connection,
    query_id,
    sql,
    output_dir
):

    result = connection.exec_driver_sql(
        "EXPLAIN FORMAT=JSON " + sql,
        execution_options={"no_parameters": True}
    )

    plan = result.scalar()

    result.close()

    plan_file = (
        output_dir /
        f"query_{query_id:03d}_plan.json"
    )

    if isinstance(plan, str):

        plan = json.loads(plan)

    plan_file.write_text(
        json.dumps(
            plan,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )


# =====================================================
# PERFORMANCE CLASSIFICATION
# =====================================================

def classify_performance(median_ms):

    if median_ms < 50:
        return "Excellent"

    if median_ms < 200:
        return "Good"

    if median_ms < 500:
        return "Acceptable"

    if median_ms < 1000:
        return "Needs Improvement"

    return "Optimization Required"


# =====================================================
# INDIVIDUAL QUERY BENCHMARK
# =====================================================

def benchmark_query(
    connection,
    query_id,
    query_name,
    sql,
    output_dir
):

    validate_query(query_id, sql)

    print("\n" + "=" * 65)

    print(f"QUERY {query_id}: {query_name}")

    print("=" * 65)

    # Warm-up execution
    for run in range(WARMUP_RUNS):

        warmup = execute_query(
            connection,
            sql
        )

        print(
            f"Warm-up {run + 1}: "
            f"{warmup['elapsed_ms']:.2f} ms"
        )

    timings = []

    fingerprints = []

    row_counts = []

    # Controlled measured executions
    for run in range(BENCHMARK_RUNS):

        result = execute_query(
            connection,
            sql
        )

        timings.append(
            result["elapsed_ms"]
        )

        fingerprints.append(
            result["fingerprint"]
        )

        row_counts.append(
            result["row_count"]
        )

        print(
            f"Run {run + 1}: "
            f"{result['elapsed_ms']:.2f} ms "
            f"| Rows: {result['row_count']}"
        )

    median_ms = statistics.median(timings)

    consistent = (
        len(set(fingerprints)) == 1
        and len(set(row_counts)) == 1
    )

    # Save estimated execution plan.
    plan_status = "PASS"

    try:

        collect_execution_plan(
            connection,
            query_id,
            sql,
            output_dir
        )

    except Exception as error:

        plan_status = "FAILED"

        print(
            f"Execution plan warning: {error}"
        )

    summary = {
        "query_id": query_id,
        "query_name": query_name,
        "warmup_runs": WARMUP_RUNS,
        "measured_runs": BENCHMARK_RUNS,
        "minimum_ms": round(min(timings), 3),
        "maximum_ms": round(max(timings), 3),
        "mean_ms": round(
            statistics.mean(timings), 3
        ),
        "median_ms": round(median_ms, 3),
        "std_dev_ms": round(
            statistics.pstdev(timings), 3
        ),
        "row_count": row_counts[0],
        "result_consistency": (
            "PASS" if consistent else "FAIL"
        ),
        "result_fingerprint": fingerprints[0],
        "execution_plan_status": plan_status,
        "performance_status": (
            classify_performance(median_ms)
        ),
        "run_status": "PASS"
    }

    print(
        f"Median time: {median_ms:.2f} ms"
    )

    print(
        f"Result consistency: "
        f"{summary['result_consistency']}"
    )

    print(
        f"Performance: "
        f"{summary['performance_status']}"
    )

    return summary


# =====================================================
# REPORT GENERATION
# =====================================================

def save_reports(
    results,
    output_dir,
    benchmark_type,
    metadata
):

    df = pd.DataFrame(results)

    csv_file = (
        output_dir /
        f"{benchmark_type}_benchmark.csv"
    )

    json_file = (
        output_dir /
        f"{benchmark_type}_benchmark.json"
    )

    df.to_csv(
        csv_file,
        index=False,
        encoding="utf-8-sig"
    )

    successful = [
        result
        for result in results
        if result["run_status"] == "PASS"
    ]

    failed = [
        result
        for result in results
        if result["run_status"] == "FAIL"
    ]

    inconsistent = [
        result
        for result in successful
        if result["result_consistency"] == "FAIL"
    ]

    report = {
        "project": "WorkIndex",
        "benchmark_type": benchmark_type,
        "generated_at": datetime.now().isoformat(),
        "database_metadata": metadata,
        "total_queries": len(results),
        "successful_queries": len(successful),
        "failed_queries": len(failed),
        "inconsistent_queries": len(inconsistent),
        "results": results
    }

    json_file.write_text(
        json.dumps(
            report,
            indent=4,
            default=str
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 80)

    print("PERFORMANCE BENCHMARK SUMMARY")

    print("=" * 80)

    if successful:

        summary_df = pd.DataFrame(successful)

        summary_df = summary_df.sort_values(
            "median_ms",
            ascending=False
        )

        display_columns = [
            "query_id",
            "query_name",
            "median_ms",
            "row_count",
            "result_consistency",
            "performance_status"
        ]

        print(
            summary_df[
                display_columns
            ].to_string(index=False)
        )

    print("\nTotal queries:", len(results))

    print("Successful:", len(successful))

    print("Failed:", len(failed))

    print("Inconsistent:", len(inconsistent))

    print("\nReports saved:")

    print(csv_file)

    print(json_file)

    return len(failed) == 0 and len(inconsistent) == 0


# =====================================================
# MAIN BENCHMARK ENGINE
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description="SQL performance benchmark"
    )

    parser.add_argument(
        "--mode",
        choices=["baseline", "optimized"],
        default="baseline"
    )

    parser.add_argument(
        "--sql-file",
        type=Path,
        default=SQL_FILE
    )

    args = parser.parse_args()

    output_dir = REPORT_DIR / args.mode

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 80)

    print("WORKINDEX")

    print("SQL PERFORMANCE BENCHMARK ENGINE")

    print("=" * 80)

    print(f"Benchmark mode: {args.mode}")

    print(f"SQL source: {args.sql_file}")

    print(f"Warm-up runs: {WARMUP_RUNS}")

    print(f"Measured runs: {BENCHMARK_RUNS}")

    queries = load_queries(args.sql_file)

    print(
        f"SQL queries extracted: {len(queries)}"
    )

    missing_queries = [
        query_id
        for query_id in TARGET_QUERIES
        if query_id not in queries
    ]

    if missing_queries:

        raise RuntimeError(
            f"Missing target queries: "
            f"{missing_queries}"
        )

    results = []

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

            connection.rollback()

            # Enforce read-only transaction.
            connection.exec_driver_sql(
                "START TRANSACTION READ ONLY"
            )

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

            metadata["sql_file_sha256"] = (
                hashlib.sha256(
                    args.sql_file.read_bytes()
                ).hexdigest()
            )

            print("\nDatabase metadata:")

            for key, value in metadata.items():

                print(f"{key}: {value}")

            for query_id, query_name in (
                TARGET_QUERIES.items()
            ):

                try:

                    summary = benchmark_query(
                        connection,
                        query_id,
                        query_name,
                        queries[query_id],
                        output_dir
                    )

                    results.append(summary)

                except Exception as error:

                    print(
                        f"\nQuery {query_id} "
                        f"FAILED: {error}"
                    )

                    results.append({
                        "query_id": query_id,
                        "query_name": query_name,
                        "run_status": "FAIL",
                        "error": str(error)
                    })

            connection.rollback()

        passed = save_reports(
            results,
            output_dir,
            args.mode,
            metadata
        )

        if passed:

            print(
                "\nBENCHMARK COMPLETED SUCCESSFULLY"
            )

        else:

            print(
                "\nBENCHMARK COMPLETED WITH ISSUES"
            )

            raise SystemExit(1)

    finally:

        engine.dispose()


if __name__ == "__main__":

    main()
