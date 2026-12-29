"""
WorkIndex
Dynamic Role Intelligence Repository
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from sqlalchemy import text

from app.database.connection import engine

from app.schemas.filters import JobFilters

from app.schemas.role_intelligence import (
    RoleSkillFilters
)

from app.repositories.filter_repository import (
    build_job_filter
)


# =====================================================
# READ-ONLY QUERY EXECUTION
# =====================================================

def execute_read_query(query, params):

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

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

        finally:

            connection.rollback()


# =====================================================
# ROLE OVERVIEW
# =====================================================

def get_role_overview(filters: JobFilters):

    where_clause, params = build_job_filter(
        filters
    )

    query = f"""
        WITH filtered_jobs AS (

            SELECT
                j.job_id,
                j.role_id,
                j.company_id,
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

        role_summary AS (

            SELECT
                role_id,

                COUNT(*) AS total_jobs,

                COUNT(DISTINCT company_id)
                    AS company_labels,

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

            GROUP BY role_id

        ),

        ranked_salaries AS (

            SELECT
                role_id,

                salary_midpoint_lpa,

                ROW_NUMBER() OVER (

                    PARTITION BY role_id

                    ORDER BY salary_midpoint_lpa

                ) AS row_num,

                COUNT(*) OVER (

                    PARTITION BY role_id

                ) AS total_rows

            FROM filtered_jobs

            WHERE salary_valid = 1

            AND salary_midpoint_lpa IS NOT NULL

        ),

        role_medians AS (

            SELECT
                role_id,

                ROUND(
                    AVG(salary_midpoint_lpa), 2
                ) AS median_salary_lpa

            FROM ranked_salaries

            WHERE row_num IN (

                FLOOR((total_rows + 1) / 2),

                FLOOR((total_rows + 2) / 2)

            )

            GROUP BY role_id

        )

        SELECT

            r.role_id,

            r.role_name,

            rs.total_jobs,

            rs.company_labels,

            rs.locations,

            rs.fresher_jobs,

            rs.early_career_jobs,

            rs.unknown_experience_jobs,

            rs.valid_salary_jobs,

            rs.average_salary_lpa,

            rm.median_salary_lpa,

            rs.remote_jobs,

            rs.hybrid_jobs,

            rs.onsite_jobs,

            ROUND(
                100.0 * rs.total_jobs
                / SUM(rs.total_jobs) OVER (), 2
            ) AS market_share_percentage,

            ROUND(
                100.0 * rs.fresher_jobs
                / rs.total_jobs, 2
            ) AS fresher_percentage,

            ROUND(
                100.0 * rs.early_career_jobs
                / rs.total_jobs, 2
            ) AS early_career_percentage,

            ROUND(
                100.0 * rs.valid_salary_jobs
                / rs.total_jobs, 2
            ) AS salary_coverage_percentage,

            DENSE_RANK() OVER (

                ORDER BY rs.total_jobs DESC

            ) AS demand_rank

        FROM role_summary rs

        JOIN roles r
            ON rs.role_id = r.role_id

        LEFT JOIN role_medians rm
            ON rs.role_id = rm.role_id

        ORDER BY
            demand_rank,
            r.role_name,
            r.role_id
    """

    rows = execute_read_query(
        query,
        params
    )

    return {

        "total_jobs": sum(
            row["total_jobs"]
            for row in rows
        ),

        "total_roles": len(rows),

        "roles": rows

    }


# =====================================================
# ROLE-WISE TOP SKILLS
# =====================================================

def get_role_top_skills(

    filters: RoleSkillFilters

):

    where_clause, params = build_job_filter(
        filters
    )

    params["top_n"] = filters.top_n

    query = f"""
        WITH filtered_jobs AS (

            SELECT
                j.job_id,
                j.role_id

            FROM job_postings j

            {where_clause}

        ),

        role_totals AS (

            SELECT
                role_id,

                COUNT(*) AS role_jobs

            FROM filtered_jobs

            GROUP BY role_id

        ),

        skill_counts AS (

            SELECT
                j.role_id,

                js.skill_id,

                COUNT(*) AS jobs_requiring_skill

            FROM filtered_jobs j

            JOIN job_skills js
                ON j.job_id = js.job_id

            GROUP BY
                j.role_id,
                js.skill_id

        ),

        ranked_skills AS (

            SELECT

                sc.role_id,

                s.skill_id,

                s.skill_name,

                sc.jobs_requiring_skill,

                ROUND(
                    100.0 * sc.jobs_requiring_skill
                    / rt.role_jobs, 2
                ) AS demand_percentage,

                ROW_NUMBER() OVER (

                    PARTITION BY sc.role_id

                    ORDER BY

                        sc.jobs_requiring_skill DESC,

                        s.skill_name,

                        s.skill_id

                ) AS skill_rank

            FROM skill_counts sc

            JOIN skills s
                ON sc.skill_id = s.skill_id

            JOIN role_totals rt
                ON sc.role_id = rt.role_id

        )

        SELECT

            r.role_id,

            r.role_name,

            rs.skill_id,

            rs.skill_name,

            rs.skill_rank,

            rs.jobs_requiring_skill,

            rs.demand_percentage

        FROM ranked_skills rs

        JOIN roles r
            ON rs.role_id = r.role_id

        WHERE rs.skill_rank <= :top_n

        ORDER BY
            r.role_name,
            rs.skill_rank
    """

    return execute_read_query(
        query,
        params
    )