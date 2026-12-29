from app.database.connection import ANALYTICS_BEGIN_SQL
from sqlalchemy import text

from app.database.connection import engine
from app.schemas.filters import JobFilters
from app.repositories.filter_repository import build_job_filter
from app.schemas.salary_intelligence import SalaryComparisonFilters

SALARY_BANDS = [
    (1, "Below 3 LPA", None, 3),
    (2, "3 to below 5 LPA", 3, 5),
    (3, "5 to below 10 LPA", 5, 10),
    (4, "10 to below 15 LPA", 10, 15),
    (5, "15 to below 20 LPA", 15, 20),
    (6, "20 to below 30 LPA", 20, 30),
    (7, "30 LPA and above", 30, None),
]


def calculate_percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(100.0 * numerator / denominator, 2)


def get_salary_overview(filters: JobFilters):

    where_clause, params = build_job_filter(filters)

    filtered_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id,
                j.salary_valid,
                j.salary_status,
                j.salary_midpoint_lpa

            FROM job_postings j

            {where_clause}
        )
    """

    overview_query = filtered_cte + """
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

        salary_summary AS (
            SELECT
                COUNT(*) AS total_jobs,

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

                MIN(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS minimum_salary_lpa,

                MAX(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS maximum_salary_lpa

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
        )

        SELECT
            s.*,
            m.median_salary_lpa

        FROM salary_summary s

        CROSS JOIN median_summary m
    """

    status_query = filtered_cte + """
        SELECT
            COALESCE(
                salary_status,
                'Unknown'
            ) AS status,

            COUNT(*) AS job_count

        FROM filtered_jobs

        GROUP BY COALESCE(
            salary_status,
            'Unknown'
        )

        ORDER BY job_count DESC, status
    """

    band_query = filtered_cte + """
        SELECT
            CASE
                WHEN salary_midpoint_lpa < 3 THEN 1
                WHEN salary_midpoint_lpa < 5 THEN 2
                WHEN salary_midpoint_lpa < 10 THEN 3
                WHEN salary_midpoint_lpa < 15 THEN 4
                WHEN salary_midpoint_lpa < 20 THEN 5
                WHEN salary_midpoint_lpa < 30 THEN 6
                ELSE 7
            END AS band_id,

            COUNT(*) AS job_count

        FROM filtered_jobs

        WHERE salary_valid = 1
          AND salary_midpoint_lpa IS NOT NULL

        GROUP BY band_id

        ORDER BY band_id
    """

    with engine.connect() as connection:

        try:
            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            overview = dict(
                connection.execute(
                    text(overview_query),
                    params
                ).mappings().one()
            )

            status_rows = [
                dict(row)
                for row in connection.execute(
                    text(status_query),
                    params
                ).mappings().all()
            ]

            band_rows = [
                dict(row)
                for row in connection.execute(
                    text(band_query),
                    params
                ).mappings().all()
            ]

        finally:
            connection.rollback()

    total_jobs = int(overview["total_jobs"])

    valid_salary_jobs = int(
        overview["valid_salary_jobs"]
    )

    overview["total_jobs"] = total_jobs

    overview["valid_salary_jobs"] = valid_salary_jobs

    overview["jobs_without_valid_salary"] = (
        total_jobs - valid_salary_jobs
    )

    overview["salary_coverage_percentage"] = (
        calculate_percentage(
            valid_salary_jobs,
            total_jobs
        )
    )

    overview["salary_status_distribution"] = [
        {
            "status": row["status"],
            "job_count": int(row["job_count"]),
            "percentage": calculate_percentage(
                int(row["job_count"]),
                total_jobs
            )
        }
        for row in status_rows
    ]

    band_counts = {
        int(row["band_id"]): int(row["job_count"])
        for row in band_rows
    }

    salary_distribution = []

    for band_id, label, minimum, maximum in SALARY_BANDS:

        job_count = band_counts.get(band_id, 0)

        salary_distribution.append({
            "band_id": band_id,
            "label": label,
            "minimum_lpa": minimum,
            "maximum_lpa": maximum,
            "job_count": job_count,
            "percentage": calculate_percentage(
                job_count,
                valid_salary_jobs
            )
        })

    overview["salary_band_distribution"] = (
        salary_distribution
    )

    return overview
def get_salary_comparison(
    filters: SalaryComparisonFilters
):

    where_clause, params = build_job_filter(filters)

    group_config = {
        "role": (
            "CAST(j.role_id AS CHAR)",
            "r.role_name",
            """
            JOIN roles r
                ON j.role_id = r.role_id
            """
        ),

        "location": (
            """
            COALESCE(
                CAST(j.location_id AS CHAR),
                'unknown'
            )
            """,
            """
            COALESCE(
                l.city_name,
                'Unknown Location'
            )
            """,
            """
            LEFT JOIN locations l
                ON j.location_id = l.location_id
            """
        ),

        "work_mode": (
            "COALESCE(j.work_mode, 'Unknown')",
            "COALESCE(j.work_mode, 'Unknown')",
            ""
        )
    }

    group_key, group_label, join_clause = (
        group_config[filters.group_by]
    )

    query = f"""
        WITH filtered_jobs AS (
            SELECT
                {group_key} AS group_key,

                {group_label} AS group_label,

                j.job_id,
                j.salary_valid,
                j.salary_midpoint_lpa

            FROM job_postings j

            {join_clause}

            {where_clause}
        ),

        group_statistics AS (
            SELECT
                group_key,
                group_label,

                COUNT(*) AS total_jobs,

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

                MIN(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS minimum_salary_lpa,

                MAX(
                    CASE
                        WHEN salary_valid = 1
                        THEN salary_midpoint_lpa
                    END
                ) AS maximum_salary_lpa

            FROM filtered_jobs

            GROUP BY
                group_key,
                group_label
        ),

        ranked_salaries AS (
            SELECT
                group_key,
                group_label,
                salary_midpoint_lpa,

                ROW_NUMBER() OVER (
                    PARTITION BY group_key
                    ORDER BY salary_midpoint_lpa
                ) AS row_num,

                COUNT(*) OVER (
                    PARTITION BY group_key
                ) AS sample_size

            FROM filtered_jobs

            WHERE salary_valid = 1

            AND salary_midpoint_lpa IS NOT NULL
        ),

        salary_quantiles AS (
            SELECT
                group_key,
                group_label,

                ROUND(
                    AVG(
                        CASE
                            WHEN row_num IN (
                                FLOOR(
                                    (sample_size + 1) / 2
                                ),

                                FLOOR(
                                    (sample_size + 2) / 2
                                )
                            )

                            THEN salary_midpoint_lpa
                        END
                    ), 2
                ) AS median_salary_lpa,

                MAX(
                    CASE
                        WHEN row_num = CEIL(
                            sample_size * 0.25
                        )
                        THEN salary_midpoint_lpa
                    END
                ) AS q1_salary_lpa,

                MAX(
                    CASE
                        WHEN row_num = CEIL(
                            sample_size * 0.75
                        )
                        THEN salary_midpoint_lpa
                    END
                ) AS q3_salary_lpa

            FROM ranked_salaries

            GROUP BY
                group_key,
                group_label
        )

        SELECT
            g.*,

            q.median_salary_lpa,
            q.q1_salary_lpa,
            q.q3_salary_lpa

        FROM group_statistics g

        LEFT JOIN salary_quantiles q

            ON g.group_key = q.group_key

            AND g.group_label = q.group_label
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

    salary_fields = [
        "average_salary_lpa",
        "median_salary_lpa",
        "minimum_salary_lpa",
        "maximum_salary_lpa",
        "q1_salary_lpa",
        "q3_salary_lpa"
    ]

    for row in rows:

        row["total_jobs"] = int(
            row["total_jobs"]
        )

        row["valid_salary_jobs"] = int(
            row["valid_salary_jobs"]
        )

        row["salary_coverage_percentage"] = (
            calculate_percentage(
                row["valid_salary_jobs"],
                row["total_jobs"]
            )
        )

        row["meets_minimum_sample"] = (
            row["valid_salary_jobs"]
            >= filters.min_salary_samples
        )

        if not row["meets_minimum_sample"]:

            for field in salary_fields:

                row[field] = None

    sort_fields = {
        "median": "median_salary_lpa",
        "average": "average_salary_lpa",
        "coverage": "salary_coverage_percentage",
        "demand": "total_jobs"
    }

    sort_field = sort_fields[filters.sort_by]

    rows.sort(
        key=lambda row: (
            row[sort_field] is None,

            -float(row[sort_field])
            if row[sort_field] is not None
            else 0,

            row["group_label"].casefold()
        )
    )

    return {
        "total_jobs": sum(
            row["total_jobs"]
            for row in rows
        ),

        "total_groups": len(rows),

        "groups_meeting_minimum_sample": sum(
            row["meets_minimum_sample"]
            for row in rows
        ),

        "group_by": filters.group_by,

        "sort_by": filters.sort_by,

        "min_salary_samples": (
            filters.min_salary_samples
        ),

        "items": rows
    }