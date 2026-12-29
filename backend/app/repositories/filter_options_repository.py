"""
WorkIndex
Dynamic Filter Options Repository
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from sqlalchemy import text

from app.database.connection import engine


def fetch_rows(connection, query, params=None):

    result = connection.execute(
        text(query),
        params or {}
    )

    try:

        return [
            dict(row)
            for row in result.mappings().all()
        ]

    finally:

        result.close()


def get_filter_options():

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            roles = fetch_rows(
                connection,
                """
                SELECT
                    r.role_id AS value,

                    r.role_name AS label,

                    COUNT(j.job_id) AS job_count

                FROM roles r

                JOIN job_postings j
                    ON r.role_id = j.role_id

                GROUP BY
                    r.role_id,
                    r.role_name

                ORDER BY label
                """
            )

            locations = fetch_rows(
                connection,
                """
                SELECT
                    l.location_id AS value,

                    l.city_name AS label,

                    COUNT(j.job_id) AS job_count

                FROM locations l

                JOIN job_postings j
                    ON l.location_id = j.location_id

                GROUP BY
                    l.location_id,
                    l.city_name

                ORDER BY label
                """
            )

            work_modes = fetch_rows(
                connection,
                """
                SELECT
                    work_mode AS value,

                    work_mode AS label,

                    COUNT(*) AS job_count

                FROM job_postings

                WHERE work_mode IN (
                    'Remote',
                    'Hybrid',
                    'On-site'
                )

                GROUP BY work_mode

                ORDER BY job_count DESC
                """
            )

            career_counts = fetch_rows(
                connection,
                """
                SELECT
                    COUNT(*) AS all_jobs,

                    COALESCE(
                        SUM(is_fresher_friendly = 1), 0
                    ) AS fresher,

                    COALESCE(
                        SUM(is_early_career = 1), 0
                    ) AS early_career,

                    COALESCE(
                        SUM(
                            experience_known = 1
                            AND is_early_career = 0
                        ), 0
                    ) AS experienced,

                    COALESCE(
                        SUM(experience_known = 0), 0
                    ) AS unknown

                FROM job_postings
                """
            )[0]

            career_stages = [

                {
                    "value": "all",
                    "label": "All experience levels",
                    "job_count": career_counts["all_jobs"]
                },

                {
                    "value": "fresher",
                    "label": "Fresher",
                    "job_count": career_counts["fresher"]
                },

                {
                    "value": "early_career",
                    "label": "Early Career",
                    "job_count": career_counts["early_career"]
                },

                {
                    "value": "experienced",
                    "label": "Experienced",
                    "job_count": career_counts["experienced"]
                },

                {
                    "value": "unknown",
                    "label": "Unknown Experience",
                    "job_count": career_counts["unknown"]
                }

            ]

            salary = fetch_rows(
                connection,
                """
                SELECT
                    MIN(salary_midpoint_lpa)
                        AS minimum_lpa,

                    MAX(salary_midpoint_lpa)
                        AS maximum_lpa,

                    COUNT(salary_midpoint_lpa)
                        AS valid_salary_jobs

                FROM job_postings

                WHERE salary_valid = 1
                """
            )[0]

            snapshot = fetch_rows(
                connection,
                """
                SELECT
                    MIN(scraped_at) AS snapshot_start,

                    MAX(scraped_at) AS snapshot_end

                FROM job_postings
                """
            )[0]

            return {
                "roles": roles,
                "locations": locations,
                "work_modes": work_modes,
                "career_stages": career_stages,
                "salary": salary,
                "snapshot_start": snapshot["snapshot_start"],
                "snapshot_end": snapshot["snapshot_end"]
            }

        finally:

            connection.rollback()


# =====================================================
# SAFE LITERAL SEARCH PATTERN
# =====================================================

def search_pattern(search: str) -> str:

    search = search.strip()

    search = search.replace("!", "!!")

    search = search.replace("%", "!%")

    search = search.replace("_", "!_")

    return f"%{search}%"


# =====================================================
# SEARCHABLE FILTER OPTIONS
# =====================================================

def search_options(

    category: str,

    search: str,

    limit: int,

    offset: int

):

    queries = {

        "companies": """
            SELECT
                c.company_id AS value,

                c.company_name AS label,

                COUNT(j.job_id) AS job_count

            FROM companies c

            JOIN job_postings j
                ON c.company_id = j.company_id

            WHERE c.company_name LIKE :search ESCAPE '!'

            GROUP BY
                c.company_id,
                c.company_name

            ORDER BY
                job_count DESC,
                label,
                value

            LIMIT :limit OFFSET :offset
        """,

        "skills": """
            SELECT
                s.skill_id AS value,

                s.skill_name AS label,

                COUNT(*) AS job_count

            FROM skills s

            JOIN job_skills js
                ON s.skill_id = js.skill_id

            WHERE s.skill_name LIKE :search ESCAPE '!'

            GROUP BY
                s.skill_id,
                s.skill_name

            ORDER BY
                job_count DESC,
                label,
                value

            LIMIT :limit OFFSET :offset
        """

    }

    if category not in queries:

        raise ValueError(
            "Unsupported filter category."
        )

    params = {

        "search": search_pattern(search),

        "limit": limit + 1,

        "offset": offset

    }

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            rows = fetch_rows(
                connection,
                queries[category],
                params
            )

            return {

                "items": rows[:limit],

                "limit": limit,

                "offset": offset,

                "has_more": len(rows) > limit

            }

        finally:

            connection.rollback()