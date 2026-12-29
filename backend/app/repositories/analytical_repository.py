"""
WorkIndex
Central Analytical SQL Repository
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

import re

from pathlib import Path
from functools import lru_cache
from types import MappingProxyType
from typing import Any, Mapping

from app.database.connection import engine


# =====================================================
# CONFIGURATION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[3]

SQL_FILE = (
    ROOT_DIR
    / "sql"
    / "summary_analysis_queries.sql"
)

EXPECTED_QUERY_IDS = set(range(1, 104))


# =====================================================
# SQL QUERY CATALOG LOADER
# =====================================================

@lru_cache(maxsize=1)
def load_query_catalog() -> Mapping[int, str]:

    if not SQL_FILE.exists():

        raise FileNotFoundError(
            f"Analytical SQL file not found: {SQL_FILE}"
        )

    content = SQL_FILE.read_text(
        encoding="utf-8-sig"
    )

    pattern = re.compile(
        r"^-- QUERY (\d+):[^\n]*",
        re.MULTILINE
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

        sql_lines = [

            line

            for line in query_block.splitlines()

            if not line.strip().startswith("--")

        ]

        sql = "\n".join(sql_lines).strip()

        sql = sql.rstrip(";").strip()

        if query_id in queries:

            raise ValueError(
                f"Duplicate query ID: {query_id}"
            )

        if not sql.upper().startswith(
            ("SELECT", "WITH")
        ):

            raise ValueError(
                f"Invalid analytical query: {query_id}"
            )

        if ";" in sql:

            raise ValueError(
                f"Multiple statements in query: {query_id}"
            )

        queries[query_id] = sql

    if set(queries) != EXPECTED_QUERY_IDS:

        raise ValueError(
            "SQL catalog does not contain all 103 queries."
        )

    return MappingProxyType(queries)


# =====================================================
# RETRIEVE QUERY BY ID
# =====================================================

def get_query(query_id: int) -> str:

    queries = load_query_catalog()

    if query_id not in queries:

        raise KeyError(
            f"Query {query_id} not found."
        )

    return queries[query_id]


# =====================================================
# EXECUTE MULTIPLE ANALYTICAL QUERIES
# =====================================================

def execute_queries(
    query_ids: tuple[int, ...]
) -> dict[int, list[dict[str, Any]]]:

    queries = {

        query_id: get_query(query_id)

        for query_id in query_ids

    }

    results = {}

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            for query_id, sql in queries.items():

                result = connection.exec_driver_sql(

                    sql,

                    execution_options={
                        "no_parameters": True
                    }

                )

                try:

                    results[query_id] = [

                        dict(row)

                        for row in result.mappings().all()

                    ]

                finally:

                    result.close()

        finally:

            connection.rollback()

    return results


# =====================================================
# EXECUTE SINGLE ANALYTICAL QUERY
# =====================================================

def execute_query(
    query_id: int
) -> list[dict[str, Any]]:

    return execute_queries(
        (query_id,)
    )[query_id]