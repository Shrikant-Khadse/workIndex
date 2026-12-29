from app.database.connection import ANALYTICS_BEGIN_SQL
from math import ceil

from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.schemas.company_intelligence import (
    CompanyFilters
)
from app.schemas.company_intelligence import (
    CompanyProfileFilters
)

def calculate_percentage(
    numerator,
    denominator
):

    if denominator == 0:
        return None

    return round(
        100.0 * numerator / denominator,
        2
    )


def escape_like(value: str):

    return (
        value.replace("!", "!!")
        .replace("%", "!%")
        .replace("_", "!_")
    )


def get_company_overview(
    filters: CompanyFilters
):

    where_clause, params = build_job_filter(filters)

    params = dict(params)

    search = (
        filters.search.strip()
        if filters.search
        else None
    )

    search_clause = ""

    if search:

        connector = (
            "AND"
            if where_clause.strip()
            else "WHERE"
        )

        search_clause = f"""
            {connector}

            c.company_name LIKE :company_search

            ESCAPE '!'
        """

        params["company_search"] = (
            f"%{escape_like(search)}%"
        )

    query_params = {
        **params,

        "min_jobs": filters.min_jobs,

        "min_salary_samples": (
            filters.min_salary_samples
        ),

        "page_size": filters.page_size,

        "offset": (
            (filters.page - 1)
            * filters.page_size
        )
    }

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id,

                j.company_id,
                c.company_name,

                j.role_id,
                j.location_id,

                j.is_fresher_friendly,
                j.is_early_career,
                j.experience_known,

                j.salary_valid,
                j.salary_midpoint_lpa,

                j.work_mode

            FROM job_postings j

            JOIN companies c

                ON j.company_id = c.company_id

            {where_clause}

            {search_clause}
        ),

        company_statistics AS (
            SELECT
                company_id,
                company_name,

                COUNT(*) AS total_jobs,

                COUNT(
                    DISTINCT role_id
                ) AS role_categories,

                COUNT(
                    DISTINCT location_id
                ) AS locations,

                SUM(
                    CASE
                        WHEN is_fresher_friendly = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS fresher_jobs,

                SUM(
                    CASE
                        WHEN is_early_career = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS early_career_jobs,

                SUM(
                    CASE
                        WHEN experience_known = 0
                        THEN 1
                        ELSE 0
                    END
                ) AS unknown_experience_jobs,

                COUNT(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS valid_salary_jobs,

                ROUND(
                    AVG(
                        CASE
                            WHEN salary_valid = 1
                            THEN salary_midpoint_lpa
                        END
                    ), 2
                ) AS average_salary_lpa,

                SUM(
                    CASE
                        WHEN work_mode = 'Remote'
                        THEN 1
                        ELSE 0
                    END
                ) AS remote_jobs,

                SUM(
                    CASE
                        WHEN work_mode = 'Hybrid'
                        THEN 1
                        ELSE 0
                    END
                ) AS hybrid_jobs,

                SUM(
                    CASE
                        WHEN work_mode = 'On-site'
                        THEN 1
                        ELSE 0
                    END
                ) AS onsite_jobs

            FROM filtered_jobs

            GROUP BY
                company_id,
                company_name
        )
    """

    summary_query = base_cte + """
        SELECT
            COUNT(*) AS total_company_labels,

            COALESCE(
                SUM(total_jobs),
                0
            ) AS total_jobs,

            COALESCE(
                SUM(fresher_jobs),
                0
            ) AS total_fresher_jobs,

            COALESCE(
                SUM(
                    CASE
                        WHEN total_jobs >= :min_jobs
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS qualifying_company_labels,

            COALESCE(
                SUM(
                    CASE
                        WHEN total_jobs >= :min_jobs
                        THEN total_jobs
                        ELSE 0
                    END
                ),
                0
            ) AS qualifying_jobs

        FROM company_statistics
    """

    sort_options = {
        "demand": "total_jobs DESC",

        "fresher_jobs": "fresher_jobs DESC",

        "fresher_percentage": (
            "fresher_jobs / NULLIF(total_jobs, 0) DESC"
        ),

        "average_salary": "average_salary_lpa DESC",

        "median_salary": "median_salary_lpa DESC",

        "salary_coverage": (
            "valid_salary_jobs / NULLIF(total_jobs, 0) DESC"
        )
    }

    sort_expression = sort_options[
        filters.sort_by
    ]

    page_query = base_cte + f"""
        , ranked_salaries AS (
            SELECT
                company_id,

                salary_midpoint_lpa,

                ROW_NUMBER() OVER (
                    PARTITION BY company_id

                    ORDER BY salary_midpoint_lpa
                ) AS row_num,

                COUNT(*) OVER (
                    PARTITION BY company_id
                ) AS sample_size

            FROM filtered_jobs

            WHERE salary_valid = 1

            AND salary_midpoint_lpa IS NOT NULL
        ),

        salary_medians AS (
            SELECT
                company_id,

                ROUND(
                    AVG(salary_midpoint_lpa),
                    2
                ) AS median_salary_lpa

            FROM ranked_salaries

            WHERE row_num IN (
                FLOOR((sample_size + 1) / 2),

                FLOOR((sample_size + 2) / 2)
            )

            GROUP BY company_id
        ),

        company_metrics AS (
            SELECT
                cs.company_id,
                cs.company_name,

                cs.total_jobs,

                cs.role_categories,
                cs.locations,

                cs.fresher_jobs,
                cs.early_career_jobs,
                cs.unknown_experience_jobs,

                cs.valid_salary_jobs,

                CASE

                    WHEN cs.valid_salary_jobs
                        >= :min_salary_samples

                    THEN cs.average_salary_lpa

                    ELSE NULL

                END AS average_salary_lpa,

                CASE

                    WHEN cs.valid_salary_jobs
                        >= :min_salary_samples

                    THEN sm.median_salary_lpa

                    ELSE NULL

                END AS median_salary_lpa,

                cs.remote_jobs,
                cs.hybrid_jobs,
                cs.onsite_jobs

            FROM company_statistics cs

            LEFT JOIN salary_medians sm

                ON cs.company_id = sm.company_id

            WHERE cs.total_jobs >= :min_jobs
        ),

        ranked_companies AS (
            SELECT
                cm.*,

                ROW_NUMBER() OVER (
                    ORDER BY

                        {sort_expression},

                        total_jobs DESC,

                        company_name,

                        company_id

                ) AS company_rank

            FROM company_metrics cm
        )

        SELECT *

        FROM ranked_companies

        ORDER BY company_rank

        LIMIT :page_size

        OFFSET :offset
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            summary = dict(
                connection.execute(
                    text(summary_query),

                    query_params

                ).mappings().one()
            )

            rows = [
                dict(row)

                for row in connection.execute(
                    text(page_query),

                    query_params

                ).mappings().all()
            ]

        finally:

            connection.rollback()

    integer_fields = [
        "company_rank",
        "total_jobs",
        "role_categories",
        "locations",
        "fresher_jobs",
        "early_career_jobs",
        "unknown_experience_jobs",
        "valid_salary_jobs",
        "remote_jobs",
        "hybrid_jobs",
        "onsite_jobs"
    ]

    total_jobs = int(
        summary["total_jobs"]
    )

    for row in rows:

        for field in integer_fields:

            row[field] = int(row[field])

        row["market_share_percentage"] = (
            calculate_percentage(
                row["total_jobs"],
                total_jobs
            )
        )

        row["fresher_percentage"] = (
            calculate_percentage(
                row["fresher_jobs"],
                row["total_jobs"]
            )
        )

        row["early_career_percentage"] = (
            calculate_percentage(
                row["early_career_jobs"],
                row["total_jobs"]
            )
        )

        row["salary_coverage_percentage"] = (
            calculate_percentage(
                row["valid_salary_jobs"],
                row["total_jobs"]
            )
        )

        row["meets_minimum_salary_sample"] = (
            row["valid_salary_jobs"]
            >= filters.min_salary_samples
        )

    qualifying_company_labels = int(
        summary["qualifying_company_labels"]
    )

    total_pages = ceil(
        qualifying_company_labels
        / filters.page_size
    )

    return {
        "total_jobs": total_jobs,

        "total_company_labels": int(
            summary["total_company_labels"]
        ),

        "qualifying_company_labels": (
            qualifying_company_labels
        ),

        "qualifying_jobs": int(
            summary["qualifying_jobs"]
        ),

        "total_fresher_jobs": int(
            summary["total_fresher_jobs"]
        ),

        "search": search,

        "sort_by": filters.sort_by,

        "min_jobs": filters.min_jobs,

        "min_salary_samples": (
            filters.min_salary_samples
        ),

        "page": filters.page,

        "page_size": filters.page_size,

        "total_pages": total_pages,

        "has_more": (
            filters.page < total_pages
        ),

        "companies": rows
    }
def get_company_profile(
    filters: CompanyProfileFilters
):

    where_clause, params = build_job_filter(filters)

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id,
                j.role_id,
                j.location_id,

                j.is_fresher_friendly,
                j.is_early_career,

                j.salary_valid,
                j.salary_midpoint_lpa,

                j.work_mode

            FROM job_postings j

            {where_clause}
        )
    """

    identity_query = """
        SELECT
            company_id,
            company_name

        FROM companies

        WHERE company_id = :company_id
    """

    summary_query = base_cte + """
        , ranked_salaries AS (
            SELECT
                salary_midpoint_lpa,

                ROW_NUMBER() OVER (
                    ORDER BY salary_midpoint_lpa
                ) AS row_num,

                COUNT(*) OVER () AS sample_size

            FROM filtered_jobs

            WHERE salary_valid = 1

            AND salary_midpoint_lpa IS NOT NULL
        ),

        population AS (
            SELECT
                COUNT(*) AS total_jobs,

                COUNT(
                    DISTINCT role_id
                ) AS role_categories,

                COUNT(
                    DISTINCT location_id
                ) AS locations,

                COUNT(
                    CASE
                        WHEN is_fresher_friendly = 1
                        THEN 1
                    END
                ) AS fresher_jobs,

                COUNT(
                    CASE
                        WHEN is_early_career = 1
                        THEN 1
                    END
                ) AS early_career_jobs,

                COUNT(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS valid_salary_jobs,

                ROUND(
                    AVG(
                        CASE
                            WHEN salary_valid = 1
                            THEN salary_midpoint_lpa
                        END
                    ), 2
                ) AS average_salary_lpa,

                COUNT(
                    CASE
                        WHEN work_mode = 'Remote'
                        THEN 1
                    END
                ) AS remote_jobs,

                COUNT(
                    CASE
                        WHEN work_mode = 'Hybrid'
                        THEN 1
                    END
                ) AS hybrid_jobs,

                COUNT(
                    CASE
                        WHEN work_mode = 'On-site'
                        THEN 1
                    END
                ) AS onsite_jobs

            FROM filtered_jobs
        ),

        median_summary AS (
            SELECT
                ROUND(
                    AVG(salary_midpoint_lpa), 2
                ) AS median_salary_lpa

            FROM ranked_salaries

            WHERE row_num IN (
                FLOOR((sample_size + 1) / 2),

                FLOOR((sample_size + 2) / 2)
            )
        ),

        skill_summary AS (
            SELECT
                COUNT(
                    DISTINCT f.job_id
                ) AS jobs_with_recorded_skills,

                COUNT(
                    DISTINCT js.skill_id
                ) AS unique_skill_labels

            FROM filtered_jobs f

            JOIN job_skills js

                ON f.job_id = js.job_id
        )

        SELECT
            p.*,

            m.median_salary_lpa,

            s.jobs_with_recorded_skills,
            s.unique_skill_labels

        FROM population p

        CROSS JOIN median_summary m

        CROSS JOIN skill_summary s
    """

    role_query = base_cte + """
        SELECT
            f.role_id,
            r.role_name,

            COUNT(*) AS job_count,

            COUNT(
                CASE
                    WHEN f.is_fresher_friendly = 1
                    THEN 1
                END
            ) AS fresher_jobs

        FROM filtered_jobs f

        JOIN roles r

            ON f.role_id = r.role_id

        GROUP BY
            f.role_id,
            r.role_name

        ORDER BY
            job_count DESC,
            r.role_name,
            f.role_id
    """

    location_query = base_cte + """
        SELECT
            f.location_id,

            COALESCE(
                l.city_name,
                'Unknown Location'
            ) AS city_name,

            COUNT(*) AS job_count,

            COUNT(
                CASE
                    WHEN f.is_fresher_friendly = 1
                    THEN 1
                END
            ) AS fresher_jobs

        FROM filtered_jobs f

        LEFT JOIN locations l

            ON f.location_id = l.location_id

        GROUP BY
            f.location_id,
            l.city_name

        ORDER BY
            job_count DESC,
            city_name,
            f.location_id
    """

    skill_query = base_cte + """
        SELECT
            js.skill_id,
            s.skill_name,

            COUNT(*) AS jobs_requiring_skill,

            COUNT(
                CASE
                    WHEN f.is_fresher_friendly = 1
                    THEN 1
                END
            ) AS fresher_jobs

        FROM filtered_jobs f

        JOIN job_skills js

            ON f.job_id = js.job_id

        JOIN skills s

            ON js.skill_id = s.skill_id

        GROUP BY
            js.skill_id,
            s.skill_name

        ORDER BY

            jobs_requiring_skill DESC,

            s.skill_name,

            js.skill_id

        LIMIT :top_n
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            identity = connection.execute(
                text(identity_query),

                {
                    "company_id": filters.company_id
                }

            ).mappings().one_or_none()

            if identity is None:

                return None

            profile = dict(identity)

            summary = dict(
                connection.execute(
                    text(summary_query),
                    params
                ).mappings().one()
            )

            role_rows = [
                dict(row)

                for row in connection.execute(
                    text(role_query),
                    params

                ).mappings().all()
            ]

            location_rows = [
                dict(row)

                for row in connection.execute(
                    text(location_query),
                    params

                ).mappings().all()
            ]

            skill_rows = [
                dict(row)

                for row in connection.execute(
                    text(skill_query),

                    {
                        **params,
                        "top_n": filters.top_n
                    }

                ).mappings().all()
            ]

        finally:

            connection.rollback()

    profile.update(summary)

    total_jobs = int(
        profile["total_jobs"]
    )

    profile["fresher_percentage"] = (
        calculate_percentage(
            int(profile["fresher_jobs"]),
            total_jobs
        )
    )

    profile["salary_coverage_percentage"] = (
        calculate_percentage(
            int(profile["valid_salary_jobs"]),
            total_jobs
        )
    )

    profile["skill_coverage_percentage"] = (
        calculate_percentage(
            int(profile["jobs_with_recorded_skills"]),
            total_jobs
        )
    )

    profile["min_salary_samples"] = (
        filters.min_salary_samples
    )

    profile["meets_minimum_salary_sample"] = (
        profile["valid_salary_jobs"]
        >= filters.min_salary_samples
    )

    if not profile["meets_minimum_salary_sample"]:

        profile["average_salary_lpa"] = None

        profile["median_salary_lpa"] = None

    for rank, row in enumerate(
        role_rows,
        start=1
    ):

        row["role_rank"] = rank

        row["share_percentage"] = (
            calculate_percentage(
                int(row["job_count"]),
                total_jobs
            )
        )

    for rank, row in enumerate(
        location_rows,
        start=1
    ):

        row["location_rank"] = rank

        row["share_percentage"] = (
            calculate_percentage(
                int(row["job_count"]),
                total_jobs
            )
        )

    for rank, row in enumerate(
        skill_rows,
        start=1
    ):

        row["skill_rank"] = rank

        row["demand_percentage"] = (
            calculate_percentage(
                int(row["jobs_requiring_skill"]),
                total_jobs
            )
        )

    profile["roles"] = role_rows

    profile["location_items"] = location_rows

    profile["skills"] = skill_rows

    return profile