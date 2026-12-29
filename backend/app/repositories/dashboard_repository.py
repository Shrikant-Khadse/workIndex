"""
WorkIndex
Dynamic Dashboard Analytics Repository
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from typing import Any

from sqlalchemy import text

from app.database.connection import engine
from app.schemas.filters import JobFilters

from app.repositories.filter_repository import (
    build_job_filter
)


def execute_dashboard_query(

    filters: JobFilters

) -> dict[str, Any]:

    where_clause, params = build_job_filter(
        filters
    )

    query = text(
        f"""
        WITH filtered_jobs AS (

            SELECT
                j.job_id,
                j.company_id,
                j.role_id,
                j.location_id,
                j.is_fresher_friendly,
                j.is_early_career,
                j.experience_known,
                j.salary_valid,
                j.salary_midpoint_lpa,
                j.work_mode

            FROM job_postings j

            {where_clause}

        ),

        market_summary AS (

            SELECT
                COUNT(*) AS total_jobs,

                COUNT(DISTINCT company_id)
                    AS company_labels,

                COUNT(DISTINCT role_id)
                    AS role_categories,

                COUNT(DISTINCT location_id)
                    AS locations,

                COALESCE(
                    SUM(is_fresher_friendly = 1), 0
                ) AS fresher_jobs,

                COALESCE(
                    SUM(is_early_career = 1), 0
                ) AS early_career_jobs,

                COALESCE(
                    SUM(experience_known = 0), 0
                ) AS unknown_experience_jobs,

                COALESCE(
                    SUM(salary_valid = 1), 0
                ) AS valid_salary_jobs,

                ROUND(
                    AVG(
                        CASE
                            WHEN salary_valid = 1
                            THEN salary_midpoint_lpa
                        END
                    ), 2
                ) AS average_salary_lpa,

                COALESCE(
                    SUM(work_mode = 'Remote'), 0
                ) AS remote_jobs,

                COALESCE(
                    SUM(work_mode = 'Hybrid'), 0
                ) AS hybrid_jobs,

                COALESCE(
                    SUM(work_mode = 'On-site'), 0
                ) AS onsite_jobs

            FROM filtered_jobs

        ),

        ranked_salaries AS (

            SELECT
                salary_midpoint_lpa,

                ROW_NUMBER() OVER (
                    ORDER BY salary_midpoint_lpa
                ) AS row_num,

                COUNT(*) OVER () AS total_rows

            FROM filtered_jobs

            WHERE salary_valid = 1

            AND salary_midpoint_lpa IS NOT NULL

        ),

        salary_summary AS (

            SELECT
                ROUND(
                    AVG(salary_midpoint_lpa), 2
                ) AS median_salary_lpa

            FROM ranked_salaries

            WHERE row_num IN (

                FLOOR((total_rows + 1) / 2),

                FLOOR((total_rows + 2) / 2)

            )

        )

        SELECT

            m.*,

            s.median_salary_lpa,

            ROUND(
                100.0 * m.fresher_jobs
                / NULLIF(m.total_jobs, 0), 2
            ) AS fresher_percentage,

            ROUND(
                100.0 * m.early_career_jobs
                / NULLIF(m.total_jobs, 0), 2
            ) AS early_career_percentage,

            ROUND(
                100.0 * m.valid_salary_jobs
                / NULLIF(m.total_jobs, 0), 2
            ) AS valid_salary_percentage

        FROM market_summary m

        CROSS JOIN salary_summary s
        """
    )

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            result = connection.execute(

                query,

                params

            )

            try:

                return dict(
                    result.mappings().one()
                )

            finally:

                result.close()

        finally:

            connection.rollback()