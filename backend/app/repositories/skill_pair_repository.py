"""
WorkIndex
Advanced Skill Combination Intelligence
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from sqlalchemy import text

from app.schemas.skill_pairs import RolePairFilters

from app.database.connection import engine

from app.schemas.skill_pairs import SkillPairFilters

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


def get_skill_pairs(filters: SkillPairFilters):

    where_clause, params = build_job_filter(filters)

    params.update({
        "top_n": filters.top_n,
        "min_association_jobs": filters.min_association_jobs,
        "min_salary_samples": filters.min_salary_samples
    })

    # =================================================
    # CHOOSE SUMMARY OR DYNAMIC EXECUTION
    # =================================================

    if not where_clause:

        source = "summary"

        pair_source = """
            SELECT
                skill_one_id,
                skill_two_id,
                pair_jobs,
                eligible_pair_jobs,
                salary_sample_size,
                average_salary_lpa,
                minimum_salary_lpa,
                maximum_salary_lpa

            FROM analytics_skill_pair_summary
        """

        if filters.sort_by == "demand":

            params["cutoff_offset"] = filters.top_n - 1

            pair_source += """
                WHERE pair_jobs >= COALESCE(
                    (
                        SELECT pair_jobs
                        FROM analytics_skill_pair_summary
                        ORDER BY pair_jobs DESC
                        LIMIT 1 OFFSET :cutoff_offset
                    ),
                    0
                )
            """

    else:

        source = "dynamic"

        pair_source = """
            SELECT
                a.skill_id AS skill_one_id,

                b.skill_id AS skill_two_id,

                COUNT(*) AS pair_jobs,

                SUM(
                    CASE WHEN j.skills_known = 1
                    THEN 1 ELSE 0 END
                ) AS eligible_pair_jobs,

                SUM(
                    CASE WHEN j.salary_valid = 1
                    THEN 1 ELSE 0 END
                ) AS salary_sample_size,

                AVG(
                    CASE WHEN j.salary_valid = 1
                    THEN j.salary_midpoint_lpa END
                ) AS average_salary_lpa,

                MIN(
                    CASE WHEN j.salary_valid = 1
                    THEN j.salary_midpoint_lpa END
                ) AS minimum_salary_lpa,

                MAX(
                    CASE WHEN j.salary_valid = 1
                    THEN j.salary_midpoint_lpa END
                ) AS maximum_salary_lpa

            FROM filtered_jobs j

            JOIN job_skills a
                ON j.job_id = a.job_id

            JOIN job_skills b
                ON a.job_id = b.job_id
                AND a.skill_id < b.skill_id

            GROUP BY
                a.skill_id,
                b.skill_id
        """

    # =================================================
    # SAFE SORTING CONFIGURATION
    # =================================================

    conditions = {
        "demand": "1 = 1",

        "lift": (
            "p.eligible_pair_jobs >= "
            ":min_association_jobs"
        ),

        "salary": (
            "p.salary_sample_size >= "
            ":min_salary_samples "
            "AND p.average_salary_lpa IS NOT NULL"
        )
    }

    ordering = {
        "demand": """
            pair_jobs DESC,
            skill_one,
            skill_two
        """,

        "lift": """
            lift DESC,
            eligible_pair_jobs DESC,
            skill_one,
            skill_two
        """,

        "salary": """
            average_salary_lpa DESC,
            salary_sample_size DESC,
            skill_one,
            skill_two
        """
    }

    # =================================================
    # POPULATION STATISTICS
    # =================================================

    population_query = f"""
        SELECT

            COUNT(*) AS total_jobs,

            COALESCE(
                SUM(j.skills_known = 1),
                0
            ) AS jobs_with_recorded_skills

        FROM job_postings j

        {where_clause}
    """

    # =================================================
    # SKILL PAIR ANALYTICS
    # =================================================

    pair_query = f"""

        WITH filtered_jobs AS (

            SELECT
                j.job_id,
                j.skills_known,
                j.salary_valid,
                j.salary_midpoint_lpa

            FROM job_postings j

            {where_clause}

        ),

        population AS (

            SELECT
                COUNT(*) AS total_jobs,

                COALESCE(
                    SUM(skills_known = 1), 0
                ) AS known_jobs

            FROM filtered_jobs

        ),

        skill_counts AS (

            SELECT
                js.skill_id,

                COUNT(*) AS skill_jobs

            FROM filtered_jobs j

            JOIN job_skills js
                ON j.job_id = js.job_id

            WHERE j.skills_known = 1

            GROUP BY js.skill_id

        ),

        pair_counts AS (

            {pair_source}

        )

        SELECT

            p.skill_one_id,

            p.skill_two_id,

            s1.skill_name AS skill_one,

            s2.skill_name AS skill_two,

            p.pair_jobs,

            ROUND(
                100.0 * p.pair_jobs
                / NULLIF(n.total_jobs, 0), 2
            ) AS support_percentage,

            p.eligible_pair_jobs,

            ROUND(
                100.0 * p.eligible_pair_jobs
                / NULLIF(n.known_jobs, 0), 2
            ) AS association_support_percentage,

            CASE
                WHEN p.eligible_pair_jobs >=
                     :min_association_jobs

                THEN ROUND(
                    100.0 * p.eligible_pair_jobs
                    / NULLIF(c1.skill_jobs, 0), 2
                )
            END AS confidence_one_to_two,

            CASE
                WHEN p.eligible_pair_jobs >=
                     :min_association_jobs

                THEN ROUND(
                    100.0 * p.eligible_pair_jobs
                    / NULLIF(c2.skill_jobs, 0), 2
                )
            END AS confidence_two_to_one,

            CASE
                WHEN p.eligible_pair_jobs >=
                     :min_association_jobs

                THEN ROUND(
                    1.0 * p.eligible_pair_jobs
                    * n.known_jobs
                    / NULLIF(
                        1.0 * c1.skill_jobs * c2.skill_jobs,
                        0
                    ), 4
                )
            END AS lift,

            p.salary_sample_size,

            ROUND(
                100.0 * p.salary_sample_size
                / NULLIF(p.pair_jobs, 0), 2
            ) AS salary_coverage_percentage,

            CASE
                WHEN p.salary_sample_size >=
                     :min_salary_samples

                THEN ROUND(p.average_salary_lpa, 2)
            END AS average_salary_lpa,

            CASE
                WHEN p.salary_sample_size >=
                     :min_salary_samples

                THEN ROUND(p.minimum_salary_lpa, 2)
            END AS minimum_salary_lpa,

            CASE
                WHEN p.salary_sample_size >=
                     :min_salary_samples

                THEN ROUND(p.maximum_salary_lpa, 2)
            END AS maximum_salary_lpa

        FROM pair_counts p

        JOIN skills s1
            ON p.skill_one_id = s1.skill_id

        JOIN skills s2
            ON p.skill_two_id = s2.skill_id

        LEFT JOIN skill_counts c1
            ON p.skill_one_id = c1.skill_id

        LEFT JOIN skill_counts c2
            ON p.skill_two_id = c2.skill_id

        CROSS JOIN population n

        WHERE {conditions[filters.sort_by]}

        ORDER BY {ordering[filters.sort_by]}

        LIMIT :top_n

    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            population = fetch_rows(
                connection,
                population_query,
                params
            )[0]

            items = fetch_rows(
                connection,
                pair_query,
                params
            )

            return {

                **population,

                "source": source,

                "sort_by": filters.sort_by,

                "items": items

            }

        finally:

            connection.rollback()
            
# =====================================================
# ROLE-WISE SKILL COMBINATION INTELLIGENCE
# =====================================================

def get_role_skill_pairs(filters: RolePairFilters):

    where_clause, params = build_job_filter(
        filters
    )

    params["top_n"] = filters.top_n

    # The role summary supports role selection,
    # but does not store other filtered populations.

    non_role_filters = filters.model_copy(
        update={"role_id": None}
    )

    extra_conditions, _ = build_job_filter(
        non_role_filters
    )

    # =================================================
    # SELECT EXECUTION STRATEGY
    # =================================================

    if not extra_conditions:

        source = "summary"

        params["cutoff_offset"] = (
            filters.top_n - 1
        )

        pair_source = """

            SELECT

                p.role_id,

                p.skill_one_id,

                p.skill_two_id,

                p.pair_jobs

            FROM (

                SELECT DISTINCT

                    rt.role_id,

                    COALESCE(

                        (
                            SELECT pair_jobs

                            FROM
                                analytics_role_skill_pair_summary s

                            WHERE s.role_id = rt.role_id

                            ORDER BY pair_jobs DESC

                            LIMIT 1 OFFSET :cutoff_offset

                        ),

                        0

                    ) AS cutoff

                FROM role_totals rt

            ) c

            JOIN analytics_role_skill_pair_summary p

                ON c.role_id = p.role_id

                AND p.pair_jobs >= c.cutoff

        """

    else:

        source = "dynamic"

        pair_source = """

            SELECT

                j.role_id,

                a.skill_id AS skill_one_id,

                b.skill_id AS skill_two_id,

                COUNT(*) AS pair_jobs

            FROM filtered_jobs j

            JOIN job_skills a

                ON j.job_id = a.job_id

            JOIN job_skills b

                ON a.job_id = b.job_id

                AND a.skill_id < b.skill_id

            GROUP BY

                j.role_id,

                a.skill_id,

                b.skill_id

        """

    # =================================================
    # FILTERED POPULATION STATISTICS
    # =================================================

    population_query = f"""

        SELECT

            COUNT(*) AS total_jobs,

            COUNT(DISTINCT j.role_id)
                AS total_roles

        FROM job_postings j

        {where_clause}

    """

    # =================================================
    # ROLE-WISE COMBINATION ANALYTICS
    # =================================================

    pair_query = f"""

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

                COUNT(*) AS total_jobs

            FROM filtered_jobs

            GROUP BY role_id

        ),

        pair_counts AS (

            {pair_source}

        ),

        ranked_pairs AS (

            SELECT

                p.*,

                ROW_NUMBER() OVER (

                    PARTITION BY p.role_id

                    ORDER BY

                        p.pair_jobs DESC,

                        p.skill_one_id,

                        p.skill_two_id

                ) AS pair_rank

            FROM pair_counts p

        )

        SELECT

            r.role_id,

            r.role_name,

            rp.pair_rank,

            rp.skill_one_id,

            rp.skill_two_id,

            s1.skill_name AS skill_one,

            s2.skill_name AS skill_two,

            rp.pair_jobs,

            ROUND(

                100.0 * rp.pair_jobs

                / NULLIF(rt.total_jobs, 0),

                2

            ) AS support_percentage

        FROM ranked_pairs rp

        JOIN roles r

            ON rp.role_id = r.role_id

        JOIN skills s1

            ON rp.skill_one_id = s1.skill_id

        JOIN skills s2

            ON rp.skill_two_id = s2.skill_id

        JOIN role_totals rt

            ON rp.role_id = rt.role_id

        WHERE rp.pair_rank <= :top_n

        ORDER BY

            r.role_name,

            rp.pair_rank

    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            population = fetch_rows(
                connection,
                population_query,
                params
            )[0]

            items = fetch_rows(
                connection,
                pair_query,
                params
            )

            return {

                **population,

                "source": source,

                "items": items

            }

        finally:

            connection.rollback()