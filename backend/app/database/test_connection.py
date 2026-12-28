
from sqlalchemy import text

from app.core.config import settings
from app.database.connection import engine


EXPECTED_TABLES = {
    "companies",
    "roles",
    "locations",
    "skills",
    "job_postings",
    "job_skills",
    "dataset_metadata"
}


def test_connection():

    print("=" * 65)
    print("WORKINDEX")
    print("DATABASE CONNECTION TEST")
    print("=" * 65)

    print(f"\nApplication: {settings.APP_NAME}")
    print(f"Version: {settings.APP_VERSION}")
    print(f"Host: {settings.DB_HOST}")
    print(f"Port: {settings.DB_PORT}")
    print(f"Database: {settings.DB_NAME}")
    print(f"Database User: {settings.DB_USER}")

    try:

        with engine.connect() as connection:

            print("\n[1/5] MySQL connection successful.")

            version = connection.execute(
                text("SELECT VERSION()")
            ).scalar_one()

            print(f"[2/5] MySQL version: {version}")

            database = connection.execute(
                text("SELECT DATABASE()")
            ).scalar_one()

            print(f"[3/5] Connected database: {database}")

            if database != settings.DB_NAME:
                raise RuntimeError(
                    "Connected to an unexpected database."
                )

            tables = connection.execute(
                text("SHOW TABLES")
            ).scalars().all()

            print("\n[4/5] Available database tables:")

            for index, table in enumerate(tables, start=1):
                print(f"    {index}. {table}")

            missing_tables = EXPECTED_TABLES - set(tables)

            if missing_tables:
                raise RuntimeError(
                    f"Missing tables: {sorted(missing_tables)}"
                )

            print(
                f"\nExpected tables verified: "
                f"{len(EXPECTED_TABLES)}/7"
            )

            total_jobs = connection.execute(
                text(
                    "SELECT COUNT(*) FROM job_postings"
                )
            ).scalar_one()

            print("\n[5/5] Job posting table accessible.")
            print(f"Current job records: {total_jobs:,}")

            print("\n" + "=" * 65)
            print("DATABASE CONNECTION TEST PASSED")
            print("=" * 65)

    finally:

        engine.dispose()


if __name__ == "__main__":
    test_connection()
