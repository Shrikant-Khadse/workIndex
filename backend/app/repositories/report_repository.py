from app.database.connection import ANALYTICS_BEGIN_SQL
import csv
import io

from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.repositories.job_repository import (
    JOB_COLUMNS,
    JOB_JOINS
)

from app.repositories.salary_repository import (
    get_salary_comparison
)

from app.repositories.insight_repository import (
    get_business_insights
)

from app.schemas.salary_intelligence import (
    SalaryComparisonFilters
)

from app.schemas.business_insights import (
    InsightFilters
)

from app.schemas.reports import (
    ReportType,
    ReportFilters
)


MAX_EXPORT_ROWS = 50000


class ExportLimitError(ValueError):

    pass


REPORT_CATALOG = [

    {
        "report_type": "jobs",

        "title": "Job Postings",

        "description": (
            "Filtered job-level analytical records."
        )
    },

    {
        "report_type": "roles",

        "title": "Role Demand",

        "description": (
            "Role-wise demand, fresher and salary metrics."
        )
    },

    {
        "report_type": "skills",

        "title": "Skill Demand",

        "description": (
            "Skill-level posting counts and demand metrics."
        )
    },

    {
        "report_type": "locations",

        "title": "Location Intelligence",

        "description": (
            "Location-wise opportunity statistics."
        )
    },

    {
        "report_type": "companies",

        "title": "Company Intelligence",

        "description": (
            "Company-label recruitment demand statistics."
        )
    },

    {
        "report_type": "salary",

        "title": "Salary Benchmarks",

        "description": (
            "Role-wise salary comparison and distribution."
        )
    },

    {
        "report_type": "insights",

        "title": "Business Insights",

        "description": (
            "Automatically generated analytical findings."
        )
    }
]


def get_report_catalog():

    return {

        "total_reports": len(
            REPORT_CATALOG
        ),

        "reports": REPORT_CATALOG
    }


def safe_csv_cell(value):

    if value is None:

        return ""

    if isinstance(value, str):

        stripped = value.lstrip()

        if (

            stripped.startswith(
                ("=", "+", "-", "@", "＝", "＋", "－", "＠")
            )

            or value.startswith(
                ("\t", "\r", "\n")
            )

        ):

            return "'" + value

    return value


def generate_csv(columns, rows):

    if len(rows) > MAX_EXPORT_ROWS:

        raise ExportLimitError(
            "Export exceeds the maximum allowed row count. "
            "Apply additional filters."
        )

    output = io.StringIO(newline="")

    writer = csv.DictWriter(

        output,

        fieldnames=columns,

        extrasaction="ignore"
    )

    writer.writeheader()

    for row in rows:

        writer.writerow({

            column: safe_csv_cell(
                row.get(column)
            )

            for column in columns
        })

    csv_bytes = output.getvalue().encode(
        "utf-8-sig"
    )

    return csv_bytes, len(rows)


def get_sql_report(
    report_type: ReportType,
    filters: ReportFilters
):

    where_clause, params = build_job_filter(
        filters
    )

    query_params = {

        **params,

        "min_salary_samples": (
            filters.min_salary_samples
        ),

        "export_limit": MAX_EXPORT_ROWS + 1
    }

    if report_type == "jobs":

        query = f"""
            SELECT

                {JOB_COLUMNS},

                COALESCE(
                    sc.recorded_skill_count,
                    0
                ) AS recorded_skill_count

            {JOB_JOINS}

            LEFT JOIN (
                SELECT
                    job_id,

                    COUNT(*) AS recorded_skill_count

                FROM job_skills

                GROUP BY job_id

            ) sc

                ON j.job_id = sc.job_id

            {where_clause}

            ORDER BY j.job_id

            LIMIT :export_limit
        """

    else:

        group_config = {

            "roles": (

                "f.role_id",

                "r.role_name",

                """
                JOIN roles r

                    ON f.role_id = r.role_id
                """
            ),

            "locations": (

                "f.location_id",

                """
                COALESCE(
                    l.city_name,
                    'Unknown Location'
                )
                """,

                """
                LEFT JOIN locations l

                    ON f.location_id = l.location_id
                """
            ),

            "companies": (

                "f.company_id",

                "c.company_name",

                """
                JOIN companies c

                    ON f.company_id = c.company_id
                """
            ),

            "skills": (

                "s.skill_id",

                "s.skill_name",

                """
                JOIN job_skills js

                    ON f.job_id = js.job_id

                JOIN skills s

                    ON js.skill_id = s.skill_id
                """
            )
        }

        group_id, group_label, group_join = (
            group_config[report_type]
        )

        query = f"""
            WITH filtered_jobs AS (
                SELECT
                    j.job_id,

                    j.role_id,
                    j.location_id,
                    j.company_id,

                    j.is_fresher_friendly,

                    j.is_early_career,

                    j.salary_valid,

                    j.salary_midpoint_lpa

                FROM job_postings j

                {where_clause}
            ),

            group_statistics AS (
                SELECT

                    {group_id} AS group_id,

                    {group_label} AS group_label,

                    COUNT(*) AS total_jobs,

                    COUNT(
                        CASE
                            WHEN
                                f.is_fresher_friendly = 1

                            THEN 1
                        END
                    ) AS fresher_jobs,

                    COUNT(
                        CASE
                            WHEN
                                f.is_early_career = 1

                            THEN 1
                        END
                    ) AS early_career_jobs,

                    COUNT(
                        CASE
                            WHEN f.salary_valid = 1

                            THEN f.salary_midpoint_lpa
                        END
                    ) AS valid_salary_jobs,

                    ROUND(
                        AVG(
                            CASE
                                WHEN
                                    f.salary_valid = 1

                                THEN f.salary_midpoint_lpa
                            END
                        ), 2
                    ) AS raw_average_salary_lpa

                FROM filtered_jobs f

                {group_join}

                GROUP BY
                    {group_id},

                    {group_label}
            ),

            population AS (
                SELECT

                    COUNT(*) AS population_jobs

                FROM filtered_jobs
            )

            SELECT
                ROW_NUMBER() OVER (

                    ORDER BY
                        g.total_jobs DESC,

                        g.group_label,

                        g.group_id

                ) AS demand_rank,

                g.group_id,

                g.group_label,

                p.population_jobs,

                g.total_jobs,

                g.fresher_jobs,

                g.early_career_jobs,

                g.valid_salary_jobs,

                ROUND(
                    100.0 * g.total_jobs

                    / NULLIF(
                        p.population_jobs,
                        0
                    ), 2

                ) AS posting_share_percentage,

                ROUND(
                    100.0 * g.fresher_jobs

                    / NULLIF(g.total_jobs, 0),

                    2

                ) AS fresher_percentage,

                ROUND(
                    100.0 * g.valid_salary_jobs

                    / NULLIF(g.total_jobs, 0),

                    2

                ) AS salary_coverage_percentage,

                CASE

                    WHEN g.valid_salary_jobs
                        >= :min_salary_samples

                    THEN g.raw_average_salary_lpa

                    ELSE NULL

                END AS average_salary_lpa,

                :min_salary_samples
                    AS minimum_salary_samples

            FROM group_statistics g

            CROSS JOIN population p

            ORDER BY demand_rank

            LIMIT :export_limit
        """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            result = connection.execute(
                text(query),

                query_params
            )

            columns = list(
                result.keys()
            )

            rows = [
                dict(row)

                for row in result.mappings().all()
            ]

        finally:

            connection.rollback()

    return columns, rows


def export_report(
    report_type: ReportType,
    filters: ReportFilters
):

    if report_type == "salary":

        filter_data = filters.model_dump()

        salary_filters = SalaryComparisonFilters(

            **filter_data,

            group_by="role",

            sort_by="median"
        )

        response = get_salary_comparison(
            salary_filters
        )

        columns = [

            "group_key",

            "group_label",

            "total_jobs",

            "valid_salary_jobs",

            "salary_coverage_percentage",

            "meets_minimum_sample",

            "average_salary_lpa",

            "median_salary_lpa",

            "minimum_salary_lpa",

            "q1_salary_lpa",

            "q3_salary_lpa",

            "maximum_salary_lpa"
        ]

        rows = response["items"]

    elif report_type == "insights":

        insight_filters = InsightFilters(
            **filters.model_dump()
        )

        response = get_business_insights(
            insight_filters
        )

        columns = [

            "insight_id",

            "category",

            "title",

            "description",

            "metric_value",

            "metric_unit",

            "numerator",

            "denominator",

            "sample_size",

            "entity_label",

            "target_page",

            "filter_key",

            "filter_value"
        ]

        rows = response["insights"]

    else:

        columns, rows = get_sql_report(

            report_type,

            filters
        )

    return generate_csv(
        columns,
        rows
    )