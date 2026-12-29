from app.database.connection import ANALYTICS_BEGIN_SQL
from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.schemas.business_insights import (
    InsightFilters
)


def percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        100.0 * numerator / denominator,
        2
    )


def get_business_insights(
    filters: InsightFilters
):

    where_clause, params = build_job_filter(
        filters
    )

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id,

                j.role_id,
                j.company_id,
                j.location_id,

                j.is_fresher_friendly,
                j.is_early_career,

                j.salary_valid,
                j.salary_midpoint_lpa,

                j.work_mode,

                j.scraped_at

            FROM job_postings j

            {where_clause}
        )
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

                MIN(scraped_at) AS snapshot_start,

                MAX(scraped_at) AS snapshot_end

            FROM filtered_jobs
        ),

        median_summary AS (
            SELECT
                ROUND(
                    AVG(salary_midpoint_lpa),
                    2
                ) AS median_salary_lpa

            FROM ranked_salaries

            WHERE row_num IN (

                FLOOR((sample_size + 1) / 2),

                FLOOR((sample_size + 2) / 2)

            )
        )

        SELECT
            p.*,

            m.median_salary_lpa

        FROM population p

        CROSS JOIN median_summary m
    """

    leaders_query = base_cte + """
        , top_role AS (
            SELECT
                r.role_id AS entity_id,

                r.role_name AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs f

            JOIN roles r

                ON f.role_id = r.role_id

            GROUP BY
                r.role_id,
                r.role_name

            ORDER BY
                job_count DESC,
                r.role_name,
                r.role_id

            LIMIT 1
        ),

        top_fresher_role AS (
            SELECT
                r.role_id AS entity_id,

                r.role_name AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs f

            JOIN roles r

                ON f.role_id = r.role_id

            WHERE f.is_fresher_friendly = 1

            GROUP BY
                r.role_id,
                r.role_name

            ORDER BY
                job_count DESC,
                r.role_name,
                r.role_id

            LIMIT 1
        ),

        top_location AS (
            SELECT
                l.location_id AS entity_id,

                l.city_name AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs f

            JOIN locations l

                ON f.location_id = l.location_id

            GROUP BY
                l.location_id,
                l.city_name

            ORDER BY
                job_count DESC,
                l.city_name,
                l.location_id

            LIMIT 1
        ),

        top_company AS (
            SELECT
                c.company_id AS entity_id,

                c.company_name AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs f

            JOIN companies c

                ON f.company_id = c.company_id

            GROUP BY
                c.company_id,
                c.company_name

            ORDER BY
                job_count DESC,
                c.company_name,
                c.company_id

            LIMIT 1
        ),

        top_skill AS (
            SELECT
                s.skill_id AS entity_id,

                s.skill_name AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs f

            JOIN job_skills js

                ON f.job_id = js.job_id

            JOIN skills s

                ON js.skill_id = s.skill_id

            GROUP BY
                s.skill_id,
                s.skill_name

            ORDER BY
                job_count DESC,
                s.skill_name,
                s.skill_id

            LIMIT 1
        ),

        top_work_mode AS (
            SELECT
                NULL AS entity_id,

                work_mode AS entity_label,

                COUNT(*) AS job_count

            FROM filtered_jobs

            WHERE work_mode IS NOT NULL

            GROUP BY work_mode

            ORDER BY
                job_count DESC,
                work_mode

            LIMIT 1
        )

        SELECT
            'role' AS kind,

            entity_id,
            entity_label,
            job_count

        FROM top_role

        UNION ALL

        SELECT
            'fresher_role',

            entity_id,
            entity_label,
            job_count

        FROM top_fresher_role

        UNION ALL

        SELECT
            'location',

            entity_id,
            entity_label,
            job_count

        FROM top_location

        UNION ALL

        SELECT
            'company',

            entity_id,
            entity_label,
            job_count

        FROM top_company

        UNION ALL

        SELECT
            'skill',

            entity_id,
            entity_label,
            job_count

        FROM top_skill

        UNION ALL

        SELECT
            'work_mode',

            entity_id,
            entity_label,
            job_count

        FROM top_work_mode
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            summary = dict(
                connection.execute(
                    text(summary_query),

                    params

                ).mappings().one()
            )

            leaders = {
                row["kind"]: dict(row)

                for row in connection.execute(
                    text(leaders_query),

                    params

                ).mappings().all()
            }

        finally:

            connection.rollback()

    total_jobs = int(
        summary["total_jobs"]
    )

    fresher_jobs = int(
        summary["fresher_jobs"]
    )

    early_career_jobs = int(
        summary["early_career_jobs"]
    )

    valid_salary_jobs = int(
        summary["valid_salary_jobs"]
    )

    insights = []

    response = {

        "total_jobs": total_jobs,

        "fresher_jobs": fresher_jobs,

        "early_career_jobs": early_career_jobs,

        "valid_salary_jobs": valid_salary_jobs,

        "snapshot_start": summary["snapshot_start"],

        "snapshot_end": summary["snapshot_end"],

        "min_salary_samples": (
            filters.min_salary_samples
        ),

        "total_insights": 0,

        "insights": insights
    }

    if total_jobs == 0:

        return response

    def add_percentage_insight(
        insight_id,
        category,
        title,
        count,
        denominator,
        target_page,
        description
    ):

        value = percentage(
            count,
            denominator
        )

        if value is None:

            return

        insights.append({

            "insight_id": insight_id,

            "category": category,

            "title": title,

            "description": description,

            "metric_value": value,

            "metric_unit": "percentage",

            "numerator": count,

            "denominator": denominator,

            "target_page": target_page
        })

    def add_leader_insight(
        kind,
        category,
        title,
        denominator,
        target_page,
        filter_key
    ):

        leader = leaders.get(kind)

        if leader is None:

            return

        count = int(
            leader["job_count"]
        )

        label = leader["entity_label"]

        share = percentage(
            count,
            denominator
        )

        filter_value = (
            label

            if kind == "work_mode"

            else leader["entity_id"]
        )

        insights.append({

            "insight_id": f"top_{kind}",

            "category": category,

            "title": title,

            "description": (
                f"{label} accounts for "
                f"{count:,} of {denominator:,} "
                f"relevant postings ({share:.2f}%)."
            ),

            "metric_value": count,

            "metric_unit": "count",

            "numerator": count,

            "denominator": denominator,

            "entity_label": label,

            "target_page": target_page,

            "filter_key": filter_key,

            "filter_value": filter_value
        })

    add_percentage_insight(

        "fresher_opportunity_share",

        "Fresher Opportunities",

        "Fresher-friendly posting share",

        fresher_jobs,

        total_jobs,

        "roles",

        (
            f"{fresher_jobs:,} of {total_jobs:,} "
            "selected postings are classified "
            "as fresher-friendly."
        )
    )

    add_percentage_insight(

        "early_career_share",

        "Experience Intelligence",

        "Early-career posting share",

        early_career_jobs,

        total_jobs,

        "roles",

        (
            f"{early_career_jobs:,} of "
            f"{total_jobs:,} selected postings "
            "are classified as early-career, "
            "including fresher opportunities."
        )
    )

    add_leader_insight(

        "role",

        "Role Intelligence",

        "Highest role demand",

        total_jobs,

        "roles",

        "role_id"
    )

    add_leader_insight(

        "fresher_role",

        "Fresher Opportunities",

        "Leading fresher role",

        fresher_jobs,

        "roles",

        "role_id"
    )

    add_leader_insight(

        "location",

        "Location Intelligence",

        "Leading location label",

        total_jobs,

        "locations",

        "location_id"
    )

    add_leader_insight(

        "company",

        "Company Intelligence",

        "Leading company label",

        total_jobs,

        "companies",

        "company_id"
    )

    add_leader_insight(

        "skill",

        "Skill Intelligence",

        "Most frequently recorded skill",

        total_jobs,

        "skills",

        "skill_id"
    )

    add_leader_insight(

        "work_mode",

        "Work Mode Intelligence",

        "Most common work mode",

        total_jobs,

        "jobs",

        "work_mode"
    )

    add_percentage_insight(

        "salary_coverage",

        "Salary Intelligence",

        "Salary transparency",

        valid_salary_jobs,

        total_jobs,

        "salary",

        (
            f"{valid_salary_jobs:,} of "
            f"{total_jobs:,} selected postings "
            "contain a valid annual salary range."
        )
    )

    if (

        valid_salary_jobs
        >= filters.min_salary_samples

        and summary["median_salary_lpa"]
        is not None

    ):

        median_salary = float(
            summary["median_salary_lpa"]
        )

        insights.append({

            "insight_id": "median_salary",

            "category": "Salary Intelligence",

            "title": "Median advertised salary midpoint",

            "description": (
                f"The median salary midpoint is "
                f"INR {median_salary:.2f} LPA, "
                f"based on {valid_salary_jobs:,} "
                "valid salary records."
            ),

            "metric_value": median_salary,

            "metric_unit": "lpa",

            "sample_size": valid_salary_jobs,

            "target_page": "salary"
        })

    response["total_insights"] = len(
        insights
    )

    return response