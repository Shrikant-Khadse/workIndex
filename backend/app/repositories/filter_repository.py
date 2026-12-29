"""
WorkIndex
Reusable Parameterized SQL Filter Builder
"""
from app.database.connection import ANALYTICS_BEGIN_SQL

from typing import Any

from sqlalchemy import text

from app.database.connection import engine
from app.schemas.filters import JobFilters


# =====================================================
# BUILD SQL FILTER CONDITIONS
# =====================================================

def build_job_filter(

    filters: JobFilters

) -> tuple[str, dict[str, Any]]:

    conditions = []

    params = {}


    # ROLE FILTER

    if filters.role_id is not None:

        conditions.append(
            "j.role_id = :role_id"
        )

        params["role_id"] = filters.role_id


    # LOCATION FILTER

    if filters.location_id is not None:

        conditions.append(
            "j.location_id = :location_id"
        )

        params["location_id"] = filters.location_id


    # COMPANY FILTER

    if filters.company_id is not None:

        conditions.append(
            "j.company_id = :company_id"
        )

        params["company_id"] = filters.company_id


    # SKILL FILTER

    if filters.skill_id is not None:

        conditions.append(
            """
            EXISTS (
                SELECT 1

                FROM job_skills js

                WHERE js.job_id = j.job_id

                AND js.skill_id = :skill_id
            )
            """
        )

        params["skill_id"] = filters.skill_id


    # WORK MODE FILTER

    if filters.work_mode is not None:

        conditions.append(
            "j.work_mode = :work_mode"
        )

        params["work_mode"] = filters.work_mode


    # CAREER STAGE FILTER

    if filters.career_stage == "fresher":

        conditions.append(
            "j.is_fresher_friendly = 1"
        )

    elif filters.career_stage == "early_career":

        conditions.append(
            "j.is_early_career = 1"
        )

    elif filters.career_stage == "experienced":

        conditions.append(
            "j.experience_known = 1"
        )

        conditions.append(
            "j.is_early_career = 0"
        )

    elif filters.career_stage == "unknown":

        conditions.append(
            "j.experience_known = 0"
        )


    # SALARY VALIDITY FILTER

    if (

        filters.min_salary_lpa is not None

        or filters.max_salary_lpa is not None

    ):

        conditions.append(
            "j.salary_valid = 1"
        )


    # MINIMUM SALARY FILTER

    if filters.min_salary_lpa is not None:

        conditions.append(
            "j.salary_midpoint_lpa >= :min_salary_lpa"
        )

        params["min_salary_lpa"] = (
            filters.min_salary_lpa
        )


    # MAXIMUM SALARY FILTER

    if filters.max_salary_lpa is not None:

        conditions.append(
            "j.salary_midpoint_lpa <= :max_salary_lpa"
        )

        params["max_salary_lpa"] = (
            filters.max_salary_lpa
        )


    # COMBINE CONDITIONS

    where_clause = ""

    if conditions:

        where_clause = (
            "WHERE " + " AND ".join(conditions)
        )

    return where_clause, params


# =====================================================
# TEST FILTERED JOB COUNTS
# =====================================================

def count_filtered_jobs(
    filters: JobFilters
) -> int:

    where_clause, params = build_job_filter(
        filters
    )

    sql = text(
        f"""
        SELECT COUNT(*)

        FROM job_postings j

        {where_clause}
        """
    )

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            result = connection.execute(
                sql,
                params
            ).scalar_one()

            return int(result)

        finally:

            connection.rollback()