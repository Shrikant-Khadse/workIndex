"""
WorkIndex
Dynamic Skill Intelligence Repository
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from sqlalchemy import text

from app.database.connection import engine

from app.schemas.skill_intelligence import (
    SkillFilters
)

from app.repositories.filter_repository import (
    build_job_filter
)


def fetch_rows(connection, query, params):

    result = connection.execute(
        text(query),
        params
    )

    try:

        return [
            dict(row)
            for row in result.mappings().all()
        ]

    finally:

        result.close()


# =====================================================
# SKILL INTELLIGENCE OVERVIEW
# =====================================================

def get_skill_overview(

    filters: SkillFilters

):

    where_clause, params = build_job_filter(
        filters
    )

    # Overall statistics within the filtered population.

    summary_query = f"""

        WITH filtered_jobs AS (

            SELECT j.job_id

            FROM job_postings j

            {where_clause}

        )

        SELECT

            COUNT(DISTINCT j.job_id)
                AS total_jobs,

            COUNT(DISTINCT js.job_id)
                AS jobs_with_skills,

            COUNT(DISTINCT js.skill_id)
                AS unique_skills,

            COUNT(js.skill_id)
                AS skill_relationships,

            ROUND(
                100.0 * COUNT(DISTINCT js.job_id)
                / NULLIF(
                    COUNT(DISTINCT j.job_id), 0
                ), 2
            ) AS skill_coverage_percentage,

            ROUND(
                COUNT(js.skill_id)
                / NULLIF(
                    COUNT(DISTINCT js.job_id), 0
                ), 2
            ) AS average_skills_per_job

        FROM filtered_jobs j

        LEFT JOIN job_skills js
            ON j.job_id = js.job_id

    """

    # Ranking and salary statistics for individual skills.

    ranking_query = f"""

        WITH filtered_jobs AS (

            SELECT
                j.job_id,

                j.is_fresher_friendly,

                j.salary_valid,

                j.salary_midpoint_lpa

            FROM job_postings j

            {where_clause}

        ),

        population AS (

            SELECT COUNT(*) AS total_jobs

            FROM filtered_jobs

        ),

        skill_counts AS (

            SELECT

                js.skill_id,

                COUNT(*) AS jobs_requiring_skill,

                COALESCE(
                    SUM(j.is_fresher_friendly = 1), 0
                ) AS fresher_jobs,

                COALESCE(
                    SUM(j.salary_valid = 1), 0
                ) AS valid_salary_jobs,

                ROUND(
                    AVG(
                        CASE

                            WHEN j.salary_valid = 1

                            THEN j.salary_midpoint_lpa

                        END
                    ), 2
                ) AS average_salary_lpa

            FROM filtered_jobs j

            JOIN job_skills js
                ON j.job_id = js.job_id

            GROUP BY js.skill_id

        )

        SELECT

            s.skill_id,

            s.skill_name,

            sc.jobs_requiring_skill,

            ROUND(
                100.0 * sc.jobs_requiring_skill
                / NULLIF(p.total_jobs, 0), 2
            ) AS demand_percentage,

            sc.fresher_jobs,

            ROUND(
                100.0 * sc.fresher_jobs
                / sc.jobs_requiring_skill, 2
            ) AS fresher_percentage,

            sc.valid_salary_jobs,

            ROUND(
                100.0 * sc.valid_salary_jobs
                / sc.jobs_requiring_skill, 2
            ) AS salary_coverage_percentage,

            sc.average_salary_lpa

        FROM skill_counts sc

        JOIN skills s
            ON sc.skill_id = s.skill_id

        CROSS JOIN population p

        ORDER BY

            sc.jobs_requiring_skill DESC,

            s.skill_name,

            s.skill_id

        LIMIT :top_n

    """

    ranking_params = {
        **params,

        "top_n": filters.top_n
    }

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            summary = fetch_rows(

                connection,

                summary_query,

                params

            )[0]

            skills = fetch_rows(

                connection,

                ranking_query,

                ranking_params

            )

            for rank, skill in enumerate(
                skills,
                start=1
            ):

                skill["skill_rank"] = rank

            return {

                **summary,

                "skills": skills

            }

        finally:

            connection.rollback()