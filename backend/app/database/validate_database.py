
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import json

import pandas as pd
from sqlalchemy import text

from app.database.connection import engine


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

REPORT_DIR = ROOT_DIR / "data" / "reports"

DATASET_PATH = (
    ROOT_DIR / "data" / "processed" /
    "cleaned_tech_jobs.csv"
)

REPORT_DIR.mkdir(parents=True, exist_ok=True)

TABLES = [
    "companies",
    "roles",
    "locations",
    "skills",
    "job_postings",
    "job_skills",
    "dataset_metadata"
]


# ==========================================
# DATABASE VALIDATION
# ==========================================

def validate_database():

    errors = []
    warnings = []

    report = {
        "validated_at":
            datetime.now().astimezone().isoformat(),
        "table_counts": {},
        "integrity_checks": {},
        "kpi_comparison": {},
        "warnings": warnings,
        "errors": errors
    }

    print("=" * 70)
    print("WORKINDEX")
    print("DATABASE INTEGRITY VALIDATION")
    print("=" * 70)

    df = pd.read_csv(
        DATASET_PATH,
        encoding="utf-8-sig",
        low_memory=False
    )

    def check(name, actual, expected):

        passed = actual == expected

        report["integrity_checks"][name] = {
            "actual": actual,
            "expected": expected,
            "status": "PASSED" if passed else "FAILED"
        }

        print(
            f"{name}: {actual} "
            f"(Expected: {expected}) "
            f"[{'PASS' if passed else 'FAIL'}]"
        )

        if not passed:
            errors.append(
                f"{name}: expected {expected}, "
                f"found {actual}"
            )

    with engine.connect() as connection:

        def scalar(query):

            return connection.execute(
                text(query)
            ).scalar_one()

        # ==================================
        # 1. TABLE RECORD COUNTS
        # ==================================

        print("\n[1/9] TABLE RECORD COUNTS")

        for table in TABLES:

            count = scalar(
                f"SELECT COUNT(*) FROM `{table}`"
            )

            report["table_counts"][table] = count

            print(f"{table}: {count:,}")

        check(
            "Total job postings",
            report["table_counts"]["job_postings"],
            len(df)
        )

        check(
            "Role count",
            report["table_counts"]["roles"],
            int(df["role_category"].nunique())
        )

        check(
            "Metadata records",
            report["table_counts"]["dataset_metadata"],
            1
        )

        # ==================================
        # 2. PRIMARY KEY VALIDATION
        # ==================================

        print("\n[2/9] PRIMARY KEY VALIDATION")

        check(
            "Duplicate job IDs",
            scalar("""
                SELECT COUNT(*) -
                       COUNT(DISTINCT job_id)
                FROM job_postings
            """),
            0
        )

        check(
            "Duplicate job-skill pairs",
            scalar("""
                SELECT COUNT(*)
                FROM (
                    SELECT job_id, skill_id
                    FROM job_skills
                    GROUP BY job_id, skill_id
                    HAVING COUNT(*) > 1
                ) duplicates
            """),
            0
        )

        database_ids = set(
            connection.execute(
                text("SELECT job_id FROM job_postings")
            ).scalars()
        )

        csv_ids = set(df["job_id"].astype(int))

        check(
            "Missing CSV job IDs",
            len(csv_ids - database_ids),
            0
        )

        check(
            "Unexpected database job IDs",
            len(database_ids - csv_ids),
            0
        )

        # ==================================
        # 3. FOREIGN KEY VALIDATION
        # ==================================

        print("\n[3/9] FOREIGN KEY VALIDATION")

        foreign_key_checks = {

            "Invalid company references": """
                SELECT COUNT(*)
                FROM job_postings j
                LEFT JOIN companies c
                    ON j.company_id = c.company_id
                WHERE c.company_id IS NULL
            """,

            "Invalid role references": """
                SELECT COUNT(*)
                FROM job_postings j
                LEFT JOIN roles r
                    ON j.role_id = r.role_id
                WHERE r.role_id IS NULL
            """,

            "Invalid location references": """
                SELECT COUNT(*)
                FROM job_postings j
                LEFT JOIN locations l
                    ON j.location_id = l.location_id
                WHERE j.location_id IS NOT NULL
                    AND l.location_id IS NULL
            """,

            "Orphan job-skill job references": """
                SELECT COUNT(*)
                FROM job_skills js
                LEFT JOIN job_postings j
                    ON js.job_id = j.job_id
                WHERE j.job_id IS NULL
            """,

            "Orphan skill references": """
                SELECT COUNT(*)
                FROM job_skills js
                LEFT JOIN skills s
                    ON js.skill_id = s.skill_id
                WHERE s.skill_id IS NULL
            """
        }

        for name, query in foreign_key_checks.items():

            check(name, scalar(query), 0)

        # ==================================
        # 4. EXPERIENCE VALIDATION
        # ==================================

        print("\n[4/9] EXPERIENCE VALIDATION")

        check(
            "Invalid experience ranges",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE experience_min_yrs < 0
                   OR experience_max_yrs <
                      experience_min_yrs
            """),
            0
        )

        check(
            "Known experience without valid range",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE experience_known = 1
                  AND (
                      experience_min_yrs IS NULL
                      OR experience_max_yrs IS NULL
                  )
            """),
            0
        )

        check(
            "Incorrect fresher classification",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE experience_known = 1
                  AND NOT (
                      is_fresher_friendly
                      <=>
                      (experience_min_yrs = 0)
                  )
            """),
            0
        )

        check(
            "Incorrect early-career classification",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE experience_known = 1
                  AND NOT (
                      is_early_career
                      <=>
                      (experience_min_yrs <= 2)
                  )
            """),
            0
        )

        # ==================================
        # 5. SALARY VALIDATION
        # ==================================

        print("\n[5/9] SALARY VALIDATION")

        check(
            "Invalid disclosed salary ranges",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE salary_valid = 1
                  AND (
                      salary_min_lpa IS NULL
                      OR salary_max_lpa IS NULL
                      OR salary_midpoint_lpa IS NULL
                      OR salary_min_lpa <= 0
                      OR salary_max_lpa < salary_min_lpa
                  )
            """),
            0
        )

        check(
            "Invalid salary records with numeric values",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings
                WHERE salary_valid = 0
                  AND (
                      salary_min_lpa IS NOT NULL
                      OR salary_max_lpa IS NOT NULL
                      OR salary_midpoint_lpa IS NOT NULL
                  )
            """),
            0
        )

        # ==================================
        # 6. SKILL RELATIONSHIP VALIDATION
        # ==================================

        print("\n[6/9] SKILL RELATIONSHIP VALIDATION")

        check(
            "Known skills without relationships",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings j
                WHERE j.skills_known = 1
                  AND NOT EXISTS (
                      SELECT 1
                      FROM job_skills js
                      WHERE js.job_id = j.job_id
                  )
            """),
            0
        )

        check(
            "Unknown skills with relationships",
            scalar("""
                SELECT COUNT(*)
                FROM job_postings j
                WHERE j.skills_known = 0
                  AND EXISTS (
                      SELECT 1
                      FROM job_skills js
                      WHERE js.job_id = j.job_id
                  )
            """),
            0
        )

        skill_count_mismatches = scalar("""
            SELECT COUNT(*)
            FROM job_postings j
            LEFT JOIN (
                SELECT job_id, COUNT(*) AS actual_count
                FROM job_skills
                GROUP BY job_id
            ) s ON j.job_id = s.job_id
            WHERE j.skills_known = 1
              AND NOT (
                  j.skills_count
                  <=>
                  COALESCE(s.actual_count, 0)
              )
        """)

        print(
            "Skill count mismatches:",
            skill_count_mismatches
        )

        if skill_count_mismatches:

            warnings.append(
                f"{skill_count_mismatches} job postings "
                "have different stored and relational "
                "skill counts."
            )

        # ==================================
        # 7. COMPANY COLLATION AUDIT
        # ==================================

        print("\n[7/9] COMPANY COLLATION AUDIT")

        csv_companies = sorted(
            df["company_name"]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )

        db_companies = set(
            connection.execute(
                text("""
                    SELECT company_name
                    FROM companies
                """)
            ).scalars()
        )

        aliases = []
        unresolved = []

        for name in csv_companies:

            if name not in db_companies:

                canonical = connection.execute(
                    text("""
                        SELECT company_name
                        FROM companies
                        WHERE company_name = :name
                    """),
                    {"name": name}
                ).scalar_one_or_none()

                if canonical is None:

                    unresolved.append(name)

                else:

                    aliases.append({
                        "csv_company_name": name,
                        "database_company_name": canonical
                    })

        print(
            f"CSV company names: {len(csv_companies):,}"
        )

        print(
            f"Database company names: "
            f"{len(db_companies):,}"
        )

        print(
            f"Collation-equivalent names: {len(aliases):,}"
        )

        check(
            "Unresolved company names",
            len(unresolved),
            0
        )

        report["company_collation"] = {
            "csv_company_names": len(csv_companies),
            "database_company_names": len(db_companies),
            "equivalent_names": len(aliases),
            "unresolved_names": unresolved
        }

        pd.DataFrame(
            aliases,
            columns=[
                "csv_company_name",
                "database_company_name"
            ]
        ).to_csv(
            REPORT_DIR / "company_collation_audit.csv",
            index=False,
            encoding="utf-8-sig"
        )

        if aliases:

            warnings.append(
                f"{len(aliases)} company-name variants "
                "resolve to existing names under MySQL "
                "collation. Review the audit report."
            )

        # ==================================
        # 8. BUSINESS KPI VALIDATION
        # ==================================

        print("\n[8/9] BUSINESS KPI VALIDATION")

        sql_kpis = connection.execute(
            text("""
                SELECT
                    COUNT(*) AS total_jobs,
                    SUM(is_fresher_friendly = 1)
                        AS fresher_jobs,
                    SUM(is_early_career = 1)
                        AS early_career_jobs,
                    SUM(experience_known = 0)
                        AS unknown_experience,
                    SUM(salary_valid = 1)
                        AS valid_salary_jobs,
                    ROUND(
                        AVG(
                            CASE
                                WHEN salary_valid = 1
                                THEN salary_midpoint_lpa
                            END
                        ), 2
                    ) AS average_salary_lpa
                FROM job_postings
            """)
        ).mappings().one()

        salary_valid = (
            df["salary_valid"]
            .astype(str)
            .str.lower()
            .eq("true")
        )

        expected_kpis = {

            "total_jobs": len(df),

            "fresher_jobs": int(
                df["is_fresher_friendly"]
                .astype(str)
                .str.lower()
                .eq("true")
                .sum()
            ),

            "early_career_jobs": int(
                df["is_early_career"]
                .astype(str)
                .str.lower()
                .eq("true")
                .sum()
            ),

            "unknown_experience": int(
                df["experience_known"]
                .astype(str)
                .str.lower()
                .eq("false")
                .sum()
            ),

            "valid_salary_jobs": int(
                salary_valid.sum()
            ),

            "average_salary_lpa": round(
                float(
                    df.loc[
                        salary_valid,
                        "salary_midpoint_lpa"
                    ].mean()
                ),
                2
            )
        }

        for name, expected in expected_kpis.items():

            actual = sql_kpis[name]

            if isinstance(expected, float):

                actual = float(actual)

            else:

                actual = int(actual)

            passed = actual == expected

            report["kpi_comparison"][name] = {
                "python": expected,
                "mysql": actual,
                "status": "PASSED" if passed else "FAILED"
            }

            check(name, actual, expected)

        # ==================================
        # 9. ROLE DISTRIBUTION VALIDATION
        # ==================================

        print("\n[9/9] ROLE DISTRIBUTION VALIDATION")

        role_rows = connection.execute(
            text("""
                SELECT
                    r.role_name,
                    COUNT(j.job_id) AS total_jobs
                FROM roles r
                LEFT JOIN job_postings j
                    ON r.role_id = j.role_id
                GROUP BY r.role_id, r.role_name
                ORDER BY total_jobs DESC
            """)
        ).all()

        sql_roles = {
            row[0]: int(row[1])
            for row in role_rows
        }

        python_roles = {
            str(role): int(count)
            for role, count in
            df["role_category"].value_counts().items()
        }

        for role in sorted(
            set(sql_roles) | set(python_roles)
        ):

            check(
                role,
                sql_roles.get(role, 0),
                python_roles.get(role, 0)
            )

        report["role_distribution"] = sql_roles

    # ======================================
    # SAVE VALIDATION REPORT
    # ======================================

    report["status"] = (
        "FAILED" if errors else "PASSED"
    )

    report["total_errors"] = len(errors)

    report["total_warnings"] = len(warnings)

    report_path = (
        REPORT_DIR / "database_validation_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 70)
    print("DATABASE VALIDATION SUMMARY")
    print("=" * 70)

    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    for error in errors:

        print(f"ERROR: {error}")

    for warning in warnings:

        print(f"WARNING: {warning}")

    print(f"\nReport saved: {report_path}")

    print(
        f"\nDATABASE INTEGRITY VALIDATION "
        f"{report['status']}"
    )

    print("=" * 70)

    if errors:

        raise SystemExit(1)


if __name__ == "__main__":

    try:

        validate_database()

    finally:

        engine.dispose()
