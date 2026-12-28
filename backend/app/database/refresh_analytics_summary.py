"""WorkIndex - transactional rebuild of skill pair summaries."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from app.database.connection import engine

ROOT_DIR = Path(__file__).resolve().parents[3]
REPORT_DIR = ROOT_DIR / "data" / "reports" / "performance" / "summary_tables"
EXPECTED_SQL = """
WITH posting_skill_counts AS (
    SELECT job_id, COUNT(*) AS skill_count
    FROM job_skills
    GROUP BY job_id
)
SELECT
    COALESCE(SUM(c.skill_count * (c.skill_count - 1) DIV 2), 0) AS pair_occurrences,
    COALESCE(SUM(CASE WHEN j.skills_known = 1
        THEN c.skill_count * (c.skill_count - 1) DIV 2 ELSE 0 END), 0) AS eligible_pair_occurrences,
    COALESCE(SUM(CASE WHEN j.salary_valid = 1
        THEN c.skill_count * (c.skill_count - 1) DIV 2 ELSE 0 END), 0) AS salary_pair_occurrences
FROM posting_skill_counts c
JOIN job_postings j ON c.job_id = j.job_id
"""

INSERT_OVERALL = """
INSERT INTO analytics_skill_pair_summary (
    skill_one_id, skill_two_id, pair_jobs, eligible_pair_jobs,
    salary_sample_size, average_salary_lpa,
    minimum_salary_lpa, maximum_salary_lpa
)
SELECT
    a.skill_id, b.skill_id, COUNT(*),
    SUM(CASE WHEN j.skills_known = 1 THEN 1 ELSE 0 END),
    SUM(CASE WHEN j.salary_valid = 1 THEN 1 ELSE 0 END),
    AVG(CASE WHEN j.salary_valid = 1 THEN j.salary_midpoint_lpa END),
    MIN(CASE WHEN j.salary_valid = 1 THEN j.salary_midpoint_lpa END),
    MAX(CASE WHEN j.salary_valid = 1 THEN j.salary_midpoint_lpa END)
FROM job_skills a
JOIN job_skills b ON a.job_id = b.job_id AND a.skill_id < b.skill_id
JOIN job_postings j ON a.job_id = j.job_id
GROUP BY a.skill_id, b.skill_id
"""

INSERT_ROLE = """
INSERT INTO analytics_role_skill_pair_summary (
    role_id, skill_one_id, skill_two_id, pair_jobs
)
SELECT j.role_id, a.skill_id, b.skill_id, COUNT(*)
FROM job_skills a
JOIN job_skills b ON a.job_id = b.job_id AND a.skill_id < b.skill_id
JOIN job_postings j ON a.job_id = j.job_id
GROUP BY j.role_id, a.skill_id, b.skill_id
"""

OVERALL_TOTALS = """
SELECT COUNT(*) AS unique_pairs,
       COALESCE(SUM(pair_jobs), 0) AS pair_occurrences,
       COALESCE(SUM(eligible_pair_jobs), 0) AS eligible_pair_occurrences,
       COALESCE(SUM(salary_sample_size), 0) AS salary_pair_occurrences
FROM analytics_skill_pair_summary
"""

ROLE_TOTALS = """
SELECT COUNT(*) AS unique_role_pairs,
       COALESCE(SUM(pair_jobs), 0) AS pair_occurrences
FROM analytics_role_skill_pair_summary
"""

PAIR_MISMATCHES = """
WITH role_totals AS (
    SELECT skill_one_id, skill_two_id, SUM(pair_jobs) AS pair_jobs
    FROM analytics_role_skill_pair_summary
    GROUP BY skill_one_id, skill_two_id
)
SELECT COUNT(*)
FROM analytics_skill_pair_summary p
LEFT JOIN role_totals r
    ON p.skill_one_id = r.skill_one_id AND p.skill_two_id = r.skill_two_id
WHERE r.pair_jobs IS NULL OR p.pair_jobs <> r.pair_jobs
"""

ROLE_ONLY_PAIRS = """
SELECT COUNT(*)
FROM analytics_role_skill_pair_summary r
LEFT JOIN analytics_skill_pair_summary p
    ON p.skill_one_id = r.skill_one_id AND p.skill_two_id = r.skill_two_id
WHERE p.skill_one_id IS NULL
"""

ORPHAN_OVERALL = """
SELECT COUNT(*)
FROM analytics_skill_pair_summary p
LEFT JOIN skills s1 ON p.skill_one_id = s1.skill_id
LEFT JOIN skills s2 ON p.skill_two_id = s2.skill_id
WHERE s1.skill_id IS NULL OR s2.skill_id IS NULL
"""

ORPHAN_ROLE = """
SELECT COUNT(*)
FROM analytics_role_skill_pair_summary p
LEFT JOIN roles r ON p.role_id = r.role_id
LEFT JOIN skills s1 ON p.skill_one_id = s1.skill_id
LEFT JOIN skills s2 ON p.skill_two_id = s2.skill_id
WHERE r.role_id IS NULL OR s1.skill_id IS NULL OR s2.skill_id IS NULL
"""

ROLE_MISMATCHES = """
WITH posting_skill_counts AS (
    SELECT job_id, COUNT(*) AS skill_count
    FROM job_skills
    GROUP BY job_id
),
expected AS (
    SELECT j.role_id,
           SUM(c.skill_count * (c.skill_count - 1) DIV 2) AS pair_jobs
    FROM posting_skill_counts c
    JOIN job_postings j ON j.job_id = c.job_id
    GROUP BY j.role_id
),
actual AS (
    SELECT role_id, SUM(pair_jobs) AS pair_jobs
    FROM analytics_role_skill_pair_summary
    GROUP BY role_id
)
SELECT COUNT(*)
FROM roles r
LEFT JOIN expected e ON r.role_id = e.role_id
LEFT JOIN actual a ON r.role_id = a.role_id
WHERE COALESCE(e.pair_jobs, 0) <> COALESCE(a.pair_jobs, 0)
"""


def execute(connection, sql):
    return connection.exec_driver_sql(
        sql, execution_options={"no_parameters": True}
    )


def int_row(connection, sql):
    row = execute(connection, sql).mappings().one()
    return {key: int(value) for key, value in row.items()}


def scalar(connection, sql):
    return execute(connection, sql).scalar_one()


def check(checks, name, actual, expected):
    passed = actual == expected
    checks.append({
        "check": name,
        "actual": actual,
        "expected": expected,
        "status": "PASS" if passed else "FAIL",
    })
    print(f"{name}: {actual:,} (Expected: {expected:,}) [{'PASS' if passed else 'FAIL'}]")


def refresh():
    started = perf_counter()
    print("=" * 75)
    print("WORKINDEX | ANALYTICAL SUMMARY REFRESH")
    print("=" * 75)
    checks = []
    # An explicit transaction isolation setting avoids accidental autocommit.
    # Do not run this rebuild concurrently with a base-dataset import.
    with engine.connect() as connection:
        connection = connection.execution_options(isolation_level="REPEATABLE READ")
        with connection.begin():
            database = scalar(connection, "SELECT DATABASE()")
            if database != "fresherhire_db":
                raise RuntimeError(f"Unexpected database: {database!r}")

            print("\n[1/5] Calculating expected base-table totals...")
            expected = int_row(connection, EXPECTED_SQL)
            if expected["pair_occurrences"] <= 0:
                raise RuntimeError("No skill pairs found. Existing summaries were not replaced.")
            for key, value in expected.items():
                print(f"{key}: {value:,}")

            print("\n[2/5] Clearing only the two derived summary tables...")
            execute(connection, "DELETE FROM analytics_role_skill_pair_summary").close()
            execute(connection, "DELETE FROM analytics_skill_pair_summary").close()

            print("\n[3/5] Building overall skill pair summary...")
            t0 = perf_counter()
            execute(connection, INSERT_OVERALL).close()
            overall_ms = round((perf_counter() - t0) * 1000, 3)
            overall = int_row(connection, OVERALL_TOTALS)
            print(f"Unique skill pairs: {overall['unique_pairs']:,}")
            print(f"Build time: {overall_ms:,.2f} ms")

            print("\n[4/5] Building role-wise skill pair summary...")
            t0 = perf_counter()
            execute(connection, INSERT_ROLE).close()
            role_ms = round((perf_counter() - t0) * 1000, 3)
            role = int_row(connection, ROLE_TOTALS)
            print(f"Unique role-skill pairs: {role['unique_role_pairs']:,}")
            print(f"Build time: {role_ms:,.2f} ms")

            print("\n[5/5] Validating the summary tables before commit...")
            for key, expected_value in expected.items():
                check(checks, f"Overall {key}", overall[key], expected_value)
            check(checks, "Role pair occurrences", role["pair_occurrences"],
                  expected["pair_occurrences"])
            check(checks, "Per-pair role total mismatches", int(scalar(connection, PAIR_MISMATCHES)), 0)
            check(checks, "Role-only pairs", int(scalar(connection, ROLE_ONLY_PAIRS)), 0)
            check(checks, "Per-role count mismatches", int(scalar(connection, ROLE_MISMATCHES)), 0)
            check(checks, "Overall orphan rows", int(scalar(connection, ORPHAN_OVERALL)), 0)
            check(checks, "Role orphan rows", int(scalar(connection, ORPHAN_ROLE)), 0)
            if any(item["status"] == "FAIL" for item in checks):
                raise RuntimeError("Summary validation failed. Transaction will roll back.")
        # Context exit commits both summaries together.
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "database": database,
        "expected": expected,
        "overall": overall,
        "role": role,
        "overall_build_ms": overall_ms,
        "role_build_ms": role_ms,
        "total_refresh_ms": round((perf_counter() - started) * 1000, 3),
        "checks": checks,
        "validation_status": "PASS",
    }


def main():
    try:
        report = refresh()
    except Exception as error:
        print(f"\nREFRESH FAILED: {error}")
        print("The refresh did not complete successfully. Check the database state before retrying.")
        raise SystemExit(1)

    print("\n" + "=" * 75)
    print("SUMMARY TABLE REFRESH COMMITTED SUCCESSFULLY")
    print(f"Validation checks: {len(report['checks'])}/{len(report['checks'])} PASS")
    print(f"Total refresh time: {report['total_refresh_ms']:,.2f} ms")

    try:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        report_path = REPORT_DIR / "summary_refresh_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Report saved: {report_path}")
    except OSError as error:
        print(f"REPORT WRITE FAILED (database refresh already committed): {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
