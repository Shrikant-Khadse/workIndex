"""One-process, read-only connection check. Run from the backend folder."""
import argparse
import getpass
import os
import sys
import warnings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", required=True)
    args = parser.parse_args()
    if not sys.stdin.isatty():
        sys.exit("Use an interactive terminal.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("TiDB workindex_app password: ")
    os.environ.update(DB_TARGET="tidb", DB_HOST=args.host, DB_PORT="4000",
                      DB_NAME="fresherhire_db", DB_USER=args.user, DB_PASSWORD=password)
    from app.core.config import settings
    if settings.DB_TARGET != "tidb":
        sys.exit("Unexpected database configuration. Stopped.")
    from app.database.connection import engine
    from sqlalchemy.exc import SQLAlchemyError
    try:
        with engine.connect() as conn:
            version, database = conn.exec_driver_sql("SELECT VERSION(), DATABASE()").one()
            if 'tidb' not in version.lower() or database != "fresherhire_db":
                sys.exit("Unexpected database or server.")
            tls = conn.exec_driver_sql("SHOW STATUS LIKE 'Ssl_cipher'").first()
            if not tls or not tls[1]:
                sys.exit("No TLS cipher reported.")
            print("Server:", version, "| Database:", database, "| TLS:", tls[1])
            counts = tuple(conn.exec_driver_sql(
                "SELECT COUNT(*), SUM(is_fresher_friendly), SUM(is_early_career), "
                "SUM(salary_valid) FROM job_postings"
            ).one())
            print("Jobs / freshers / early career / valid salaries:", *counts)
            if counts != (21123, 1285, 5814, 2058):
                sys.exit("Snapshot counts differ. Check the selected database.")
            print("PASS: SQLAlchemy cloud connection and four snapshot checks")
    except SQLAlchemyError as exc:
        original = getattr(exc, "orig", exc)
        code = getattr(original, "args", [None])[0] if original.args else None
        sys.exit(f"Database check failed: {type(original).__name__}, code "
                 f"{code if isinstance(code, int) else 'unavailable'}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
