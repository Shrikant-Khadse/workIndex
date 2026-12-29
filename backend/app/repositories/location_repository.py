from app.database.connection import ANALYTICS_BEGIN_SQL
from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.schemas.location_intelligence import (
    LocationFilters
)

from app.schemas.location_intelligence import (
    LocationBreakdownFilters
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


def get_location_overview(
    filters: LocationFilters
):

    where_clause, params = build_job_filter(filters)

    query = f"""
        SELECT
            j.location_id,

            COALESCE(
                l.city_name,
                'Unknown Location'
            ) AS city_name,

            COUNT(*) AS total_jobs,

            COUNT(
                DISTINCT j.company_id
            ) AS company_labels,

            COUNT(
                DISTINCT j.role_id
            ) AS role_categories,

            SUM(
                CASE
                    WHEN j.is_fresher_friendly = 1
                    THEN 1
                    ELSE 0
                END
            ) AS fresher_jobs,

            SUM(
                CASE
                    WHEN j.is_early_career = 1
                    THEN 1
                    ELSE 0
                END
            ) AS early_career_jobs,

            SUM(
                CASE
                    WHEN j.experience_known = 0
                    THEN 1
                    ELSE 0
                END
            ) AS unknown_experience_jobs,

            COUNT(
                CASE
                    WHEN j.salary_valid = 1
                    THEN j.salary_midpoint_lpa
                END
            ) AS valid_salary_jobs,

            SUM(
                CASE
                    WHEN j.work_mode = 'Remote'
                    THEN 1
                    ELSE 0
                END
            ) AS remote_jobs,

            SUM(
                CASE
                    WHEN j.work_mode = 'Hybrid'
                    THEN 1
                    ELSE 0
                END
            ) AS hybrid_jobs,

            SUM(
                CASE
                    WHEN j.work_mode = 'On-site'
                    THEN 1
                    ELSE 0
                END
            ) AS onsite_jobs

        FROM job_postings j

        LEFT JOIN locations l

            ON j.location_id = l.location_id

        {where_clause}

        GROUP BY
            j.location_id,
            l.city_name
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            rows = [
                dict(row)

                for row in connection.execute(
                    text(query),
                    params
                ).mappings().all()
            ]

        finally:

            connection.rollback()

    integer_fields = [
        "total_jobs",
        "company_labels",
        "role_categories",
        "fresher_jobs",
        "early_career_jobs",
        "unknown_experience_jobs",
        "valid_salary_jobs",
        "remote_jobs",
        "hybrid_jobs",
        "onsite_jobs"
    ]

    for row in rows:

        for field in integer_fields:

            row[field] = int(row[field])

        row["is_remote_label"] = (
            row["city_name"].strip().casefold()
            == "remote"
        )

    total_jobs = sum(
        row["total_jobs"]
        for row in rows
    )

    total_fresher_jobs = sum(
        row["fresher_jobs"]
        for row in rows
    )

    total_remote_jobs = sum(
        row["remote_jobs"]
        for row in rows
    )

    total_location_labels = sum(
        row["location_id"] is not None
        for row in rows
    )

    remote_location_label_jobs = sum(
        row["total_jobs"]
        for row in rows
        if row["is_remote_label"]
    )

    for row in rows:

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

        row["fresher_market_share_percentage"] = (
            calculate_percentage(
                row["fresher_jobs"],
                total_fresher_jobs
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

    qualifying_rows = [
        row
        for row in rows
        if row["total_jobs"] >= filters.min_jobs
    ]

    sort_fields = {
        "demand": "total_jobs",

        "fresher_jobs": "fresher_jobs",

        "fresher_percentage": "fresher_percentage",

        "remote_jobs": "remote_jobs",

        "salary_coverage": "salary_coverage_percentage"
    }

    sort_field = sort_fields[filters.sort_by]

    qualifying_rows.sort(
        key=lambda row: (
            row[sort_field] is None,

            -float(row[sort_field])

            if row[sort_field] is not None

            else 0,

            -row["total_jobs"],

            row["city_name"].casefold(),

            row["location_id"] or 0
        )
    )

    for rank, row in enumerate(
        qualifying_rows,
        start=1
    ):

        row["location_rank"] = rank

    return {
        "total_jobs": total_jobs,

        "total_location_labels": total_location_labels,

        "total_groups": len(rows),

        "qualifying_groups": len(qualifying_rows),

        "total_fresher_jobs": total_fresher_jobs,

        "total_remote_jobs": total_remote_jobs,

        "remote_location_label_jobs": (
            remote_location_label_jobs
        ),

        "sort_by": filters.sort_by,

        "min_jobs": filters.min_jobs,

        "locations": qualifying_rows
    }
def get_location_breakdown(
    filters: LocationBreakdownFilters
):

    where_clause, params = build_job_filter(filters)

    query_params = {
        **params,
        "top_n": filters.top_n,
        "min_jobs": filters.min_jobs
    }

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id,
                j.location_id,
                j.role_id,
                j.is_fresher_friendly

            FROM job_postings j

            {where_clause}
        ),

        location_totals AS (
            SELECT
                location_id,

                COUNT(*) AS total_jobs

            FROM filtered_jobs

            GROUP BY location_id
        )
    """

    summary_query = base_cte + """
        SELECT
            location_id,
            total_jobs

        FROM location_totals
    """

    role_query = base_cte + """
        , role_counts AS (
            SELECT
                f.location_id,
                f.role_id,

                COUNT(*) AS role_jobs,

                SUM(
                    CASE
                        WHEN f.is_fresher_friendly = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS fresher_jobs

            FROM filtered_jobs f

            JOIN location_totals t

                ON f.location_id <=> t.location_id

            WHERE t.total_jobs >= :min_jobs

            GROUP BY
                f.location_id,
                f.role_id
        ),

        ranked_roles AS (
            SELECT
                rc.*,

                r.role_name,

                ROW_NUMBER() OVER (
                    PARTITION BY rc.location_id

                    ORDER BY
                        rc.role_jobs DESC,
                        r.role_name,
                        rc.role_id

                ) AS role_rank

            FROM role_counts rc

            JOIN roles r

                ON rc.role_id = r.role_id
        )

        SELECT
            r.location_id,

            COALESCE(
                l.city_name,
                'Unknown Location'
            ) AS city_name,

            r.role_id,
            r.role_name,
            r.role_rank,

            t.total_jobs AS location_total_jobs,

            r.role_jobs,
            r.fresher_jobs,

            ROUND(
                100.0 * r.role_jobs
                / NULLIF(t.total_jobs, 0),
                2
            ) AS role_share_percentage

        FROM ranked_roles r

        LEFT JOIN locations l

            ON r.location_id = l.location_id

        JOIN location_totals t

            ON r.location_id <=> t.location_id

        ORDER BY
            t.total_jobs DESC,
            city_name,
            r.location_id,
            r.role_rank
    """

    skill_query = base_cte + """
        , skill_counts AS (
            SELECT
                f.location_id,
                js.skill_id,

                COUNT(*) AS jobs_requiring_skill,

                SUM(
                    CASE
                        WHEN f.is_fresher_friendly = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS fresher_jobs

            FROM filtered_jobs f

            JOIN location_totals t

                ON f.location_id <=> t.location_id

            JOIN job_skills js

                ON f.job_id = js.job_id

            WHERE t.total_jobs >= :min_jobs

            GROUP BY
                f.location_id,
                js.skill_id
        ),

        ranked_skills AS (
            SELECT
                sc.*,

                s.skill_name,

                ROW_NUMBER() OVER (
                    PARTITION BY sc.location_id

                    ORDER BY
                        sc.jobs_requiring_skill DESC,
                        s.skill_name,
                        sc.skill_id

                ) AS skill_rank

            FROM skill_counts sc

            JOIN skills s

                ON sc.skill_id = s.skill_id
        )

        SELECT
            s.location_id,

            COALESCE(
                l.city_name,
                'Unknown Location'
            ) AS city_name,

            s.skill_id,
            s.skill_name,
            s.skill_rank,

            t.total_jobs AS location_total_jobs,

            s.jobs_requiring_skill,
            s.fresher_jobs,

            ROUND(
                100.0 * s.jobs_requiring_skill
                / NULLIF(t.total_jobs, 0),
                2
            ) AS demand_percentage

        FROM ranked_skills s

        LEFT JOIN locations l

            ON s.location_id = l.location_id

        JOIN location_totals t

            ON s.location_id <=> t.location_id

        WHERE s.skill_rank <= :top_n

        ORDER BY
            t.total_jobs DESC,
            city_name,
            s.location_id,
            s.skill_rank
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            summary_rows = [
                dict(row)

                for row in connection.execute(
                    text(summary_query),
                    params
                ).mappings().all()
            ]

            role_rows = [
                dict(row)

                for row in connection.execute(
                    text(role_query),
                    query_params
                ).mappings().all()
            ]

            skill_rows = [
                dict(row)

                for row in connection.execute(
                    text(skill_query),
                    query_params
                ).mappings().all()
            ]

        finally:

            connection.rollback()

    qualifying_groups = [
        row

        for row in summary_rows

        if row["total_jobs"] >= filters.min_jobs
    ]

    return {
        "total_jobs": sum(
            int(row["total_jobs"])
            for row in summary_rows
        ),

        "total_groups": len(summary_rows),

        "qualifying_groups": len(
            qualifying_groups
        ),

        "qualifying_jobs": sum(
            int(row["total_jobs"])
            for row in qualifying_groups
        ),

        "top_n": filters.top_n,

        "min_jobs": filters.min_jobs,

        "role_items": role_rows,

        "skill_items": skill_rows
    }