from app.database.connection import ANALYTICS_BEGIN_SQL
from math import ceil

from urllib.parse import urlsplit

from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.schemas.job_explorer import (
    JobExplorerFilters
)


JOB_COLUMNS = """
    j.job_id,
    j.job_title,

    j.company_id,
    c.company_name,

    j.role_id,
    r.role_name,

    j.location_id,

    COALESCE(
        l.city_name,
        'Unknown Location'
    ) AS city_name,

    j.work_mode,

    j.experience_known,

    CASE
        WHEN j.experience_known = 1

        THEN j.experience_min_yrs

        ELSE NULL

    END AS experience_min_yrs,

    CASE
        WHEN j.experience_known = 1

        THEN j.experience_max_yrs

        ELSE NULL

    END AS experience_max_yrs,

    j.is_fresher_friendly,
    j.is_early_career,

    j.salary_valid,
    j.salary_status,

    CASE
        WHEN j.salary_valid = 1

        THEN j.salary_min_lpa

        ELSE NULL

    END AS salary_min_lpa,

    CASE
        WHEN j.salary_valid = 1

        THEN j.salary_max_lpa

        ELSE NULL

    END AS salary_max_lpa,

    CASE
        WHEN j.salary_valid = 1

        THEN j.salary_midpoint_lpa

        ELSE NULL

    END AS salary_midpoint_lpa,

    j.scraped_at
"""


JOB_JOINS = """
    FROM job_postings j

    JOIN companies c

        ON j.company_id = c.company_id

    JOIN roles r

        ON j.role_id = r.role_id

    LEFT JOIN locations l

        ON j.location_id = l.location_id
"""


def escape_like(value: str):

    return (
        value.replace("!", "!!")
        .replace("%", "!%")
        .replace("_", "!_")
    )


def attach_job_skills(connection, rows):

    if not rows:

        return rows

    skill_params = {
        f"job_{index}": row["job_id"]

        for index, row in enumerate(rows)
    }

    placeholders = ", ".join(
        f":{name}"
        for name in skill_params
    )

    query = f"""
        SELECT
            js.job_id,

            s.skill_id,
            s.skill_name

        FROM job_skills js

        JOIN skills s

            ON js.skill_id = s.skill_id

        WHERE js.job_id IN (
            {placeholders}
        )

        ORDER BY
            js.job_id,

            s.skill_name,

            s.skill_id
    """

    skill_rows = connection.execute(
        text(query),

        skill_params

    ).mappings().all()

    skills_by_job = {}

    for skill in skill_rows:

        skills_by_job.setdefault(
            skill["job_id"],
            []
        ).append({

            "skill_id": skill["skill_id"],

            "skill_name": skill["skill_name"]
        })

    for row in rows:

        row["skills"] = skills_by_job.get(
            row["job_id"],
            []
        )

        row["recorded_skill_count"] = len(
            row["skills"]
        )

    return rows


def get_jobs(
    filters: JobExplorerFilters
):

    where_clause, params = build_job_filter(
        filters
    )

    params = dict(params)

    search = (
        filters.search.strip()
        if filters.search
        else None
    )

    conditions = []

    if search:

        conditions.append("""
            (
                j.job_title LIKE :search ESCAPE '!'

                OR c.company_name LIKE :search ESCAPE '!'

                OR r.role_name LIKE :search ESCAPE '!'

                OR l.city_name LIKE :search ESCAPE '!'
            )
        """)

        params["search"] = (
            f"%{escape_like(search)}%"
        )

    if filters.valid_salary_only:

        conditions.append("""
            j.salary_valid = 1

            AND j.salary_midpoint_lpa IS NOT NULL
        """)

    if conditions:

        connector = (
            " AND "
            if where_clause.strip()
            else " WHERE "
        )

        where_clause = (
            where_clause

            + connector

            + " AND ".join(
                conditions
            )
        )

    sort_options = {

        "job_id": """
            j.job_id ASC
        """,

        "title": """
            j.job_title ASC,
            j.job_id ASC
        """,

        "salary_high": """
            salary_midpoint_lpa IS NULL,

            salary_midpoint_lpa DESC,

            j.job_id ASC
        """,

        "salary_low": """
            salary_midpoint_lpa IS NULL,

            salary_midpoint_lpa ASC,

            j.job_id ASC
        """,

        "experience_low": """
            experience_min_yrs IS NULL,

            experience_min_yrs ASC,

            j.job_id ASC
        """
    }

    order_clause = sort_options[
        filters.sort_by
    ]

    summary_query = f"""
        SELECT
            COUNT(*) AS total_jobs,

            COUNT(
                CASE
                    WHEN j.is_fresher_friendly = 1

                    THEN 1
                END
            ) AS fresher_jobs,

            COUNT(
                CASE
                    WHEN j.salary_valid = 1

                    THEN j.salary_midpoint_lpa
                END
            ) AS valid_salary_jobs

        {JOB_JOINS}

        {where_clause}
    """

    page_query = f"""
        SELECT

            {JOB_COLUMNS}

        {JOB_JOINS}

        {where_clause}

        ORDER BY

            {order_clause}

        LIMIT :page_size

        OFFSET :offset
    """

    page_params = {

        **params,

        "page_size": filters.page_size,

        "offset": (
            (filters.page - 1)
            * filters.page_size
        )
    }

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

            rows = [
                dict(row)

                for row in connection.execute(
                    text(page_query),

                    page_params

                ).mappings().all()
            ]

            attach_job_skills(
                connection,
                rows
            )

        finally:

            connection.rollback()

    total_jobs = int(
        summary["total_jobs"]
    )

    total_pages = ceil(
        total_jobs / filters.page_size
    )

    return {

        "total_jobs": total_jobs,

        "fresher_jobs": int(
            summary["fresher_jobs"]
        ),

        "valid_salary_jobs": int(
            summary["valid_salary_jobs"]
        ),

        "search": search,

        "sort_by": filters.sort_by,

        "valid_salary_only": (
            filters.valid_salary_only
        ),

        "page": filters.page,

        "page_size": filters.page_size,

        "total_pages": total_pages,

        "has_more": (
            filters.page < total_pages
        ),

        "jobs": rows
    }


def sanitize_job_url(value):

    if not value:

        return None

    value = value.strip()

    if any(
        character.isspace()
        for character in value
    ):

        return None

    try:

        parsed = urlsplit(value)

        if parsed.scheme not in (
            "http",
            "https"
        ):

            return None

        if not parsed.hostname:

            return None

        if (
            parsed.username is not None

            or parsed.password is not None
        ):

            return None

        return value

    except ValueError:

        return None


def get_job_detail(job_id: int):

    query = f"""
        SELECT

            {JOB_COLUMNS},

            j.job_description,

            j.job_url,

            j.experience_raw,

            j.salary_raw,

            j.posted_date_raw,

            j.data_source

        {JOB_JOINS}

        WHERE j.job_id = :job_id
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            row = connection.execute(
                text(query),

                {"job_id": job_id}

            ).mappings().one_or_none()

            if row is None:

                return None

            job = dict(row)

            attach_job_skills(
                connection,
                [job]
            )

        finally:

            connection.rollback()

    job["job_url"] = sanitize_job_url(
        job["job_url"]
    )

    return job