
from pathlib import Path
from decimal import Decimal
from datetime import datetime
import json
import time

import pandas as pd

from sqlalchemy import (
    MetaData,
    Table,
    select,
    func,
    text
)

from sqlalchemy.dialects.mysql import insert as mysql_insert

from app.database.connection import engine


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    ROOT_DIR / "data" / "processed" /
    "cleaned_tech_jobs.csv"
)

REPORT_DIR = ROOT_DIR / "data" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

BATCH_SIZE = 1000

EXPECTED_RECORDS = 21123

TABLE_NAMES = [
    "companies",
    "roles",
    "locations",
    "skills",
    "job_postings",
    "job_skills",
    "dataset_metadata"
]


# ==========================================
# DATA CONVERSION FUNCTIONS
# ==========================================

def clean_value(value):

    if pd.isna(value):
        return None

    if isinstance(value, str):

        value = value.strip()

        if not value:
            return None

    return value


def to_text(value):

    value = clean_value(value)

    return str(value) if value is not None else None


def to_integer(value):

    value = clean_value(value)

    if value is None:
        return None

    number = Decimal(str(value))

    if number != number.to_integral_value():
        raise ValueError(f"Invalid integer: {value}")

    return int(number)


def to_decimal(value):

    value = clean_value(value)

    if value is None:
        return None

    number = Decimal(str(value))

    if not number.is_finite():
        raise ValueError(f"Invalid decimal: {value}")

    return number


def to_boolean(value):

    value = clean_value(value)

    if value is None:
        return None

    value = str(value).strip().lower()

    if value in {"true", "1", "1.0"}:
        return True

    if value in {"false", "0", "0.0"}:
        return False

    raise ValueError(f"Invalid Boolean: {value}")


def to_date(value):

    value = clean_value(value)

    if value is None:
        return None

    return pd.to_datetime(
        value,
        errors="raise"
    ).date()


def parse_skills(value):

    value = to_text(value)

    if value is None:
        return []

    skills = [
        skill.strip()
        for skill in value.split(",")
        if skill.strip()
    ]

    return list(dict.fromkeys(skills))


# ==========================================
# BATCH INSERT FUNCTION
# ==========================================

def batch_insert(connection, table, records):

    total = len(records)

    if total == 0:
        print(f"{table.name}: No records to insert.")
        return

    for start in range(0, total, BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        connection.execute(
            table.insert(),
            batch
        )

        completed = min(start + len(batch), total)

        print(
            f"\r{table.name}: "
            f"{completed:,}/{total:,} inserted",
            end="",
            flush=True
        )

    print()


# ==========================================
# MASTER TABLE IMPORT
# ==========================================

def import_master_table(
    connection,
    table,
    values,
    name_column,
    id_column
):

    unique_values = sorted({
        str(value).strip()
        for value in values
        if clean_value(value) is not None
    })

    max_length = table.c[name_column].type.length

    for value in unique_values:

        if len(value) > max_length:
            raise ValueError(
                f"{table.name}: Value exceeds "
                f"column length: {value}"
            )

    records = [
        {name_column: value}
        for value in unique_values
    ]

    # MySQL may consider case or accent variants
    # equivalent under its configured collation.

    for start in range(0, len(records), BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        statement = mysql_insert(table)

        statement = statement.on_duplicate_key_update(
            **{
                name_column: table.c[name_column]
            }
        )

        connection.execute(statement, batch)

    result = connection.execute(
        select(
            table.c[id_column],
            table.c[name_column]
        )
    ).all()

    mapping = {
        row[1]: row[0]
        for row in result
    }

    # Resolve names merged by MySQL collation.

    aliases = 0

    for value in unique_values:

        if value not in mapping:

            resolved_id = connection.execute(
                select(table.c[id_column]).where(
                    table.c[name_column] == value
                )
            ).scalar_one()

            mapping[value] = resolved_id

            aliases += 1

    actual_count = len(result)

    print(
        f"{table.name}: "
        f"{actual_count:,} unique records"
    )

    if aliases:

        print(
            f"  Collation-equivalent names: "
            f"{aliases:,}"
        )

    return mapping, aliases


# ==========================================
# BUILD JOB POSTING RECORDS
# ==========================================

def build_job_records(
    df,
    company_map,
    role_map,
    location_map
):

    records = []

    for row in df.to_dict("records"):

        company = to_text(row["company_name"])

        role = to_text(row["role_category"])

        city = to_text(row["primary_city"])

        record = {

            "job_id":
                to_integer(row["job_id"]),

            "company_id":
                company_map[company],

            "role_id":
                role_map[role],

            "location_id":
                location_map.get(city),

            "job_title":
                to_text(row["job_title"]),

            "company_rating":
                to_decimal(row["company_rating"]),

            "company_size_bucket":
                to_text(row["company_size_bucket"]),

            "location_raw":
                to_text(row["location"]),

            "scraped_city":
                to_text(row["scraped_city"]),

            "experience_raw":
                to_text(row["experience_raw"]),

            "experience_min_yrs":
                to_decimal(row["experience_min_yrs"]),

            "experience_max_yrs":
                to_decimal(row["experience_max_yrs"]),

            "experience_known":
                to_boolean(row["experience_known"]),

            "experience_tier":
                to_text(row["experience_tier"]),

            "is_fresher_friendly":
                to_boolean(row["is_fresher_friendly"]),

            "is_early_career":
                to_boolean(row["is_early_career"]),

            "is_senior":
                to_boolean(row["is_senior"]),

            "fresher_eligibility":
                to_text(row["fresher_eligibility"]),

            "salary_raw":
                to_text(row["salary_raw"]),

            "salary_min_lpa":
                to_decimal(row["salary_min_lpa"]),

            "salary_max_lpa":
                to_decimal(row["salary_max_lpa"]),

            "salary_midpoint_lpa":
                to_decimal(row["salary_midpoint_lpa"]),

            "salary_valid":
                to_boolean(row["salary_valid"]),

            "salary_status":
                to_text(row["salary_status"]),

            "salary_tier":
                to_text(row["salary_tier"]),

            "skills_count":
                to_integer(row["skills_count"]),

            "skills_known":
                to_boolean(row["skills_known"]),

            "skill_domain":
                to_text(row["skill_domain"]),

            "work_mode":
                to_text(row["work_mode"]),

            "job_description":
                to_text(row["job_description"]),

            "job_url":
                to_text(row["job_url"]),

            "posted_date_raw":
                to_text(row["posted_date_raw"]),

            "days_since_posted":
                to_decimal(row["days_since_posted"]),

            "scraped_at":
                to_date(row["scraped_at"]),

            "data_source":
                to_text(row["data_source"])
        }

        records.append(record)

    return records


# ==========================================
# BUILD JOB-SKILL RELATIONSHIPS
# ==========================================

def build_job_skill_records(df, skill_map):

    relationships = set()

    for row in df[
        ["job_id", "skills_normalized"]
    ].itertuples(index=False):

        job_id = int(row.job_id)

        skills = parse_skills(
            row.skills_normalized
        )

        for skill in skills:

            skill_id = skill_map[skill]

            relationships.add(
                (job_id, skill_id)
            )

    return [
        {
            "job_id": job_id,
            "skill_id": skill_id
        }
        for job_id, skill_id in sorted(relationships)
    ]


# ==========================================
# MAIN ETL PIPELINE
# ==========================================

def import_dataset():

    start_time = time.perf_counter()

    print("=" * 70)
    print("WORKINDEX")
    print("MYSQL DATA IMPORT PIPELINE")
    print("=" * 70)

    # --------------------------------------
    # 1. Extract cleaned dataset
    # --------------------------------------

    print("\n[1/10] LOADING CLEANED DATASET")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    df = pd.read_csv(
        DATASET_PATH,
        encoding="utf-8-sig",
        low_memory=False
    )

    if len(df) != EXPECTED_RECORDS:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS} records, "
            f"found {len(df)}."
        )

    if df["job_id"].duplicated().any():
        raise ValueError("Duplicate job IDs detected.")

    print(f"Records: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    # --------------------------------------
    # 2. Extract unique skills
    # --------------------------------------

    print("\n[2/10] EXTRACTING SKILLS")

    all_skills = set()

    for value in df["skills_normalized"]:

        all_skills.update(
            parse_skills(value)
        )

    print(
        f"Unique normalized skills: "
        f"{len(all_skills):,}"
    )

    metadata = MetaData()

    summary = {}

    # All database changes use one transaction.
    # An exception automatically rolls back
    # the inserted records.

    with engine.begin() as connection:

        tables = {
            name: Table(
                name,
                metadata,
                autoload_with=connection
            )
            for name in TABLE_NAMES
        }

        # ----------------------------------
        # 3. Prevent duplicate imports
        # ----------------------------------

        print("\n[3/10] CHECKING DATABASE STATE")

        for name, table in tables.items():

            count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            if count > 0:

                raise RuntimeError(
                    f"Import stopped: {name} already "
                    f"contains {count:,} records. "
                    "No existing data was deleted."
                )

        print("All seven tables are empty.")

        # ----------------------------------
        # 4. Import companies
        # ----------------------------------

        print("\n[4/10] IMPORTING COMPANIES")

        company_map, company_aliases = import_master_table(
            connection,
            tables["companies"],
            df["company_name"],
            "company_name",
            "company_id"
        )

        # ----------------------------------
        # 5. Import roles
        # ----------------------------------

        print("\n[5/10] IMPORTING ROLES")

        role_map, role_aliases = import_master_table(
            connection,
            tables["roles"],
            df["role_category"],
            "role_name",
            "role_id"
        )

        # ----------------------------------
        # 6. Import locations
        # ----------------------------------

        print("\n[6/10] IMPORTING LOCATIONS")

        location_map, location_aliases = import_master_table(
            connection,
            tables["locations"],
            df["primary_city"],
            "city_name",
            "location_id"
        )

        # ----------------------------------
        # 7. Import skills
        # ----------------------------------

        print("\n[7/10] IMPORTING SKILLS")

        skill_map, skill_aliases = import_master_table(
            connection,
            tables["skills"],
            all_skills,
            "skill_name",
            "skill_id"
        )

        # ----------------------------------
        # 8. Import job postings
        # ----------------------------------

        print("\n[8/10] IMPORTING JOB POSTINGS")

        job_records = build_job_records(
            df,
            company_map,
            role_map,
            location_map
        )

        batch_insert(
            connection,
            tables["job_postings"],
            job_records
        )

        # ----------------------------------
        # 9. Import job-skill relationships
        # ----------------------------------

        print("\n[9/10] IMPORTING JOB-SKILL RELATIONSHIPS")

        job_skill_records = build_job_skill_records(
            df,
            skill_map
        )

        print(
            f"Relationships prepared: "
            f"{len(job_skill_records):,}"
        )

        batch_insert(
            connection,
            tables["job_skills"],
            job_skill_records
        )

        # ----------------------------------
        # 10. Metadata and validation
        # ----------------------------------

        print("\n[10/10] METADATA AND VALIDATION")

        snapshot_date = pd.to_datetime(
            df["scraped_at"],
            errors="raise"
        ).max().date()

        metadata_record = {

            "dataset_name":
                "Indian Tech Job Market 2026",

            "source_name":
                "Kaggle / Naukri.com (as attributed)",

            "source_url":
                "https://www.kaggle.com/datasets/"
                "shree0910/india-tech-job-market-2026-23k-records",

            "original_records":
                23201,

            "cleaned_records":
                len(df),

            "snapshot_date":
                snapshot_date,

            "license_status":
                "Not independently verified",

            "limitations":
                "Historical job posting dataset. "
                "Source provenance is not independently "
                "verified. Dataset title and recorded "
                "snapshot date differ. "
                "Salary disclosure is limited. "
                "Job postings do not represent actual "
                "hiring outcomes. "
                "Some company and skill names may be "
                "merged under MySQL collation."
        }

        connection.execute(
            tables["dataset_metadata"].insert(),
            metadata_record
        )

        database_counts = {}

        for name, table in tables.items():

            count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            database_counts[name] = count

            print(f"{name}: {count:,}")

        expected_counts = {

            "companies":
                len(set(company_map.values())),

            "roles":
                len(set(role_map.values())),

            "locations":
                len(set(location_map.values())),

            "skills":
                len(set(skill_map.values())),

            "job_postings":
                EXPECTED_RECORDS,

            "job_skills":
                len(job_skill_records),

            "dataset_metadata":
                1
        }

        for table, expected in expected_counts.items():

            actual = database_counts[table]

            if actual != expected:

                raise RuntimeError(
                    f"{table}: Expected {expected}, "
                    f"found {actual}."
                )

        # Compare major KPIs against the CSV.

        kpis = connection.execute(
            text("""
                SELECT
                    COUNT(*) AS total_jobs,
                    SUM(is_fresher_friendly = 1)
                        AS fresher_jobs,
                    SUM(is_early_career = 1)
                        AS early_career_jobs,
                    SUM(salary_valid = 1)
                        AS valid_salary_jobs
                FROM job_postings
            """)
        ).mappings().one()

        actual_kpis = {
            key: int(value)
            for key, value in kpis.items()
        }

        expected_kpis = {

            "total_jobs": len(df),

            "fresher_jobs": sum(
                to_boolean(v) is True
                for v in df["is_fresher_friendly"]
            ),

            "early_career_jobs": sum(
                to_boolean(v) is True
                for v in df["is_early_career"]
            ),

            "valid_salary_jobs": sum(
                to_boolean(v) is True
                for v in df["salary_valid"]
            )
        }

        if actual_kpis != expected_kpis:

            raise RuntimeError(
                f"KPI mismatch: "
                f"{actual_kpis} != {expected_kpis}"
            )

        summary = {

            "status": "SUCCESS",

            "dataset": DATASET_PATH.name,

            "imported_at":
                datetime.now().astimezone().isoformat(),

            "snapshot_date":
                str(snapshot_date),

            "database_counts":
                database_counts,

            "collation_aliases": {

                "companies": company_aliases,

                "roles": role_aliases,

                "locations": location_aliases,

                "skills": skill_aliases
            },

            "verified_kpis":
                actual_kpis
        }

        print("\nAll record counts verified.")
        print("All primary KPIs verified.")

    # Transaction has committed successfully.

    elapsed = round(
        time.perf_counter() - start_time,
        2
    )

    summary["execution_seconds"] = elapsed

    report_path = (
        REPORT_DIR / "database_import_summary.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 70)
    print("DATABASE IMPORT SUCCESSFUL")
    print("=" * 70)

    print(f"Job postings: {len(df):,}")

    print(
        f"Job-skill relationships: "
        f"{len(job_skill_records):,}"
    )

    print(f"Execution time: {elapsed} seconds")

    print(f"Report saved: {report_path}")

    print("=" * 70)


if __name__ == "__main__":

    try:

        import_dataset()

    except Exception as error:

        print("\nIMPORT FAILED")
        print(f"Error: {error}")

        raise

    finally:

        engine.dispose()
