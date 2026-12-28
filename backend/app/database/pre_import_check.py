
from pathlib import Path
import json

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.types import String, Integer

from app.database.connection import engine


# ==========================================
# PROJECT PATHS
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    ROOT_DIR / "data" / "processed" / "cleaned_tech_jobs.csv"
)

REPORT_DIR = ROOT_DIR / "data" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# VALIDATION CONFIGURATION
# ==========================================

EXPECTED_RECORDS = 21123

REQUIRED_COLUMNS = [
    "job_id",
    "job_title",
    "company_name",
    "role_category",
    "primary_city",
    "experience_min_yrs",
    "experience_max_yrs",
    "experience_known",
    "is_fresher_friendly",
    "is_early_career",
    "salary_min_lpa",
    "salary_max_lpa",
    "salary_midpoint_lpa",
    "salary_valid",
    "skills_normalized",
    "skills_known",
    "scraped_at"
]

BOOLEAN_COLUMNS = [
    "experience_known",
    "is_fresher_friendly",
    "is_early_career",
    "is_senior",
    "salary_valid",
    "skills_known"
]

MANDATORY_COLUMNS = [
    "job_id",
    "job_title",
    "company_name",
    "role_category",
    "experience_known",
    "salary_valid"
]


# ==========================================
# MAIN VALIDATION
# ==========================================

def run_validation():

    errors = []
    warnings = []
    summary = {}

    print("=" * 70)
    print("WORKINDEX")
    print("PRE-IMPORT DATA VALIDATION")
    print("=" * 70)

    # --------------------------------------
    # 1. Load cleaned dataset
    # --------------------------------------

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    df = pd.read_csv(
        DATASET_PATH,
        encoding="utf-8-sig",
        low_memory=False
    )

    summary["total_records"] = len(df)
    summary["total_columns"] = len(df.columns)

    print("\n[1/9] DATASET LOADED")
    print(f"Records: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    if len(df) != EXPECTED_RECORDS:
        errors.append("Unexpected dataset record count.")

    # --------------------------------------
    # 2. Required columns
    # --------------------------------------

    print("\n[2/9] REQUIRED COLUMNS")

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    print("All required columns available.")

    # --------------------------------------
    # 3. Job ID validation
    # --------------------------------------

    print("\n[3/9] JOB ID VALIDATION")

    job_ids = pd.to_numeric(
        df["job_id"],
        errors="coerce"
    )

    invalid_ids = (
        job_ids.isna()
        | (job_ids % 1 != 0)
        | (job_ids < -2147483648)
        | (job_ids > 2147483647)
    ).sum()

    duplicate_ids = job_ids.duplicated().sum()

    print(f"Original data type: {df['job_id'].dtype}")
    print(f"Invalid integer IDs: {invalid_ids}")
    print(f"Duplicate IDs: {duplicate_ids}")
    print(f"Minimum ID: {job_ids.min()}")
    print(f"Maximum ID: {job_ids.max()}")

    if invalid_ids:
        errors.append("Invalid MySQL INT job IDs.")

    if duplicate_ids:
        errors.append("Duplicate job IDs.")

    # --------------------------------------
    # 4. Mandatory fields
    # --------------------------------------

    print("\n[4/9] MANDATORY FIELDS")

    for column in MANDATORY_COLUMNS:

        missing = (
            df[column].isna()
            | df[column].astype(str).str.strip().eq("")
        ).sum()

        print(f"{column}: {missing} missing")

        if missing:
            errors.append(
                f"{column}: {missing} missing values."
            )

    # --------------------------------------
    # 5. Boolean validation
    # --------------------------------------

    print("\n[5/9] BOOLEAN VALIDATION")

    valid_boolean_values = {
        "true", "false", "1", "0", "1.0", "0.0"
    }

    for column in BOOLEAN_COLUMNS:

        if column not in df.columns:
            errors.append(f"Missing Boolean field: {column}")
            continue

        values = set(
            df[column]
            .dropna()
            .astype(str)
            .str.strip()
            .str.lower()
            .unique()
        )

        invalid_values = values - valid_boolean_values

        print(f"{column}: {sorted(values)}")

        if invalid_values:
            errors.append(
                f"{column}: invalid values {invalid_values}"
            )

    # --------------------------------------
    # 6. Database schema compatibility
    # --------------------------------------

    print("\n[6/9] MYSQL SCHEMA COMPATIBILITY")

    inspector = inspect(engine)

    field_checks = []

    mappings = {
        "companies": {
            "company_name": "company_name"
        },
        "roles": {
            "role_name": "role_category"
        },
        "locations": {
            "city_name": "primary_city"
        }
    }

    mappings["job_postings"] = {
        col["name"]: col["name"]
        for col in inspector.get_columns("job_postings")
        if col["name"] in df.columns
    }

    mappings["job_postings"]["location_raw"] = "location"

    for table, mapping in mappings.items():

        for db_column in inspector.get_columns(table):

            name = db_column["name"]
            column_type = db_column["type"]

            if name not in mapping:
                continue

            csv_column = mapping[name]

            if csv_column not in df.columns:
                errors.append(
                    f"Missing source field: {csv_column}"
                )
                continue

            if (
                isinstance(column_type, String)
                and column_type.length is not None
            ):

                lengths = (
                    df[csv_column]
                    .dropna()
                    .astype(str)
                    .str.len()
                )

                max_length = (
                    int(lengths.max())
                    if not lengths.empty else 0
                )

                limit = column_type.length

                exceeded = int((lengths > limit).sum())

                field_checks.append({
                    "table": table,
                    "database_column": name,
                    "csv_column": csv_column,
                    "maximum_data_length": max_length,
                    "database_limit": limit,
                    "records_exceeding_limit": exceeded
                })

                print(
                    f"{table}.{name}: "
                    f"{max_length}/{limit} characters"
                )

                if exceeded:
                    errors.append(
                        f"{table}.{name}: "
                        f"{exceeded} records exceed limit."
                    )

    pd.DataFrame(field_checks).to_csv(
        REPORT_DIR / "database_field_validation.csv",
        index=False
    )

    # --------------------------------------
    # 7. Salary and experience checks
    # --------------------------------------

    print("\n[7/9] NUMERIC RANGE VALIDATION")

    exp_min = pd.to_numeric(
        df["experience_min_yrs"], errors="coerce"
    )

    exp_max = pd.to_numeric(
        df["experience_max_yrs"], errors="coerce"
    )

    invalid_experience = (
        (exp_min < 0)
        | (exp_max < exp_min)
    ).sum()

    salary_min = pd.to_numeric(
        df["salary_min_lpa"], errors="coerce"
    )

    salary_max = pd.to_numeric(
        df["salary_max_lpa"], errors="coerce"
    )

    invalid_salary = (
        (salary_min <= 0)
        | (salary_max < salary_min)
    ).sum()

    print(f"Invalid experience ranges: {invalid_experience}")
    print(f"Invalid salary ranges: {invalid_salary}")

    if invalid_experience:
        errors.append("Invalid experience ranges.")

    if invalid_salary:
        errors.append("Invalid salary ranges.")

    # --------------------------------------
    # 8. Master table statistics
    # --------------------------------------

    print("\n[8/9] MASTER DATA STATISTICS")

    summary["unique_companies"] = int(
        df["company_name"].nunique()
    )

    summary["unique_roles"] = int(
        df["role_category"].nunique()
    )

    summary["unique_locations"] = int(
        df["primary_city"].nunique()
    )

    for key in [
        "unique_companies",
        "unique_roles",
        "unique_locations"
    ]:
        print(f"{key}: {summary[key]:,}")

    print("\nSample normalized skills:")

    samples = (
        df["skills_normalized"]
        .dropna()
        .head(5)
        .tolist()
    )

    for index, sample in enumerate(samples, 1):
        print(f"{index}. {sample}")

    summary["skill_samples"] = samples

    print("\nRole categories:")

    for role, count in (
        df["role_category"].value_counts().items()
    ):
        print(f"  {role}: {count:,}")

    # --------------------------------------
    # 9. Existing database records
    # --------------------------------------

    print("\n[9/9] EXISTING DATABASE RECORDS")

    tables = [
        "companies",
        "roles",
        "locations",
        "skills",
        "job_postings",
        "job_skills",
        "dataset_metadata"
    ]

    database_counts = {}

    with engine.connect() as connection:

        for table in tables:

            count = connection.execute(
                text(f"SELECT COUNT(*) FROM `{table}`")
            ).scalar_one()

            database_counts[table] = count

            print(f"{table}: {count:,}")

            if count > 0:
                warnings.append(
                    f"{table} already contains records."
                )

    summary["database_counts"] = database_counts

    # --------------------------------------
    # Save final report
    # --------------------------------------

    summary["errors"] = errors
    summary["warnings"] = warnings

    summary["validation_status"] = (
        "PASSED" if not errors else "FAILED"
    )

    report_path = (
        REPORT_DIR / "pre_import_validation.json"
    )

    with open(
        report_path, "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)

    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    for error in errors:
        print(f"ERROR: {error}")

    for warning in warnings:
        print(f"WARNING: {warning}")

    print(f"\nReport saved: {report_path}")

    print(
        f"\nPRE-IMPORT VALIDATION "
        f"{summary['validation_status']}"
    )

    print("=" * 70)

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":

    try:
        run_validation()

    finally:
        engine.dispose()
