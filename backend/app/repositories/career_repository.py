from app.database.connection import ANALYTICS_BEGIN_SQL
from sqlalchemy import text

from app.database.connection import engine

from app.repositories.filter_repository import (
    build_job_filter
)

from app.schemas.career_intelligence import (
    CareerMatchRequest
)

from app.schemas.career_intelligence import (
    SkillGapRequest
)

class UnknownSkillsError(ValueError):

    def __init__(self, skill_ids):

        self.skill_ids = skill_ids

        super().__init__("Unknown skill IDs")


def get_career_matches(
    request: CareerMatchRequest
):

    where_clause, params = build_job_filter(request)

    selected_ids = request.selected_skill_ids

    selected_id_set = set(selected_ids)

    skill_params = {
        f"selected_skill_{index}": skill_id

        for index, skill_id in enumerate(
            selected_ids
        )
    }

    skill_placeholders = ", ".join(
        f":{name}"
        for name in skill_params
    )

    query_params = {
        **params,
        **skill_params,

        "min_match_percentage": (
            request.min_match_percentage
        ),

        "top_n": request.top_n
    }

    selected_skills_query = f"""
        SELECT
            skill_id,
            skill_name

        FROM skills

        WHERE skill_id IN (
            {skill_placeholders}
        )

        ORDER BY skill_name, skill_id
    """

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id

            FROM job_postings j

            {where_clause}
        ),

        job_skill_counts AS (
            SELECT
                f.job_id,

                COUNT(
                    js.skill_id
                ) AS recorded_skill_count,

                COUNT(
                    CASE
                        WHEN js.skill_id IN (
                            {skill_placeholders}
                        )

                        THEN 1
                    END
                ) AS matched_skill_count

            FROM filtered_jobs f

            LEFT JOIN job_skills js

                ON f.job_id = js.job_id

            GROUP BY f.job_id
        ),

        scored_jobs AS (
            SELECT
                job_id,

                recorded_skill_count,

                matched_skill_count,

                recorded_skill_count -
                    matched_skill_count
                    AS missing_skill_count,

                100.0 * matched_skill_count
                    / NULLIF(
                        recorded_skill_count,
                        0
                    ) AS match_percentage

            FROM job_skill_counts
        )
    """

    summary_query = base_cte + """
        SELECT
            COUNT(*) AS total_jobs,

            COUNT(
                CASE
                    WHEN recorded_skill_count > 0
                    THEN 1
                END
            ) AS jobs_with_recorded_skills,

            COUNT(
                CASE
                    WHEN recorded_skill_count = 0
                    THEN 1
                END
            ) AS jobs_without_recorded_skills,

            COUNT(
                CASE
                    WHEN matched_skill_count > 0
                    THEN 1
                END
            ) AS jobs_with_any_match,

            COUNT(
                CASE
                    WHEN match_percentage = 100
                    THEN 1
                END
            ) AS full_match_jobs,

            COUNT(
                CASE
                    WHEN match_percentage
                        >= :min_match_percentage
                    THEN 1
                END
            ) AS qualifying_jobs,

            ROUND(
                AVG(match_percentage),
                2
            ) AS average_match_percentage,

            COUNT(
                CASE
                    WHEN match_percentage = 0
                    THEN 1
                END
            ) AS zero_match_jobs,

            COUNT(
                CASE
                    WHEN match_percentage > 0
                    AND match_percentage < 50
                    THEN 1
                END
            ) AS below_50_jobs,

            COUNT(
                CASE
                    WHEN match_percentage >= 50
                    AND match_percentage < 75
                    THEN 1
                END
            ) AS between_50_75_jobs,

            COUNT(
                CASE
                    WHEN match_percentage >= 75
                    AND match_percentage < 100
                    THEN 1
                END
            ) AS between_75_100_jobs

        FROM scored_jobs
    """

    matches_query = base_cte + """
        SELECT
            j.job_id,
            j.job_title,

            c.company_id,
            c.company_name,

            r.role_id,
            r.role_name,

            j.location_id,

            COALESCE(
                l.city_name,
                'Unknown Location'
            ) AS city_name,

            j.work_mode,

            j.is_fresher_friendly,

            CASE
                WHEN j.salary_valid = 1

                THEN j.salary_midpoint_lpa

                ELSE NULL

            END AS salary_midpoint_lpa,

            sj.recorded_skill_count,
            sj.matched_skill_count,
            sj.missing_skill_count,

            ROUND(
                sj.match_percentage,
                2
            ) AS match_percentage

        FROM scored_jobs sj

        JOIN job_postings j

            ON sj.job_id = j.job_id

        JOIN companies c

            ON j.company_id = c.company_id

        JOIN roles r

            ON j.role_id = r.role_id

        LEFT JOIN locations l

            ON j.location_id = l.location_id

        WHERE sj.match_percentage
            >= :min_match_percentage

        ORDER BY
            sj.match_percentage DESC,

            sj.matched_skill_count DESC,

            j.job_id

        LIMIT :top_n
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            selected_skills = [
                dict(row)

                for row in connection.execute(
                    text(selected_skills_query),

                    skill_params

                ).mappings().all()
            ]

            found_ids = {
                row["skill_id"]
                for row in selected_skills
            }

            unknown_ids = sorted(
                selected_id_set - found_ids
            )

            if unknown_ids:

                raise UnknownSkillsError(
                    unknown_ids
                )

            summary = dict(
                connection.execute(
                    text(summary_query),

                    query_params

                ).mappings().one()
            )

            matches = [
                dict(row)

                for row in connection.execute(
                    text(matches_query),

                    query_params

                ).mappings().all()
            ]

            skill_details = []

            if matches:

                job_params = {
                    f"matched_job_{index}": row["job_id"]

                    for index, row in enumerate(
                        matches
                    )
                }

                job_placeholders = ", ".join(
                    f":{name}"
                    for name in job_params
                )

                details_query = f"""
                    SELECT
                        js.job_id,

                        s.skill_id,
                        s.skill_name

                    FROM job_skills js

                    JOIN skills s

                        ON js.skill_id = s.skill_id

                    WHERE js.job_id IN (
                        {job_placeholders}
                    )

                    ORDER BY
                        js.job_id,
                        s.skill_name,
                        s.skill_id
                """

                skill_details = [
                    dict(row)

                    for row in connection.execute(
                        text(details_query),

                        job_params

                    ).mappings().all()
                ]

        finally:

            connection.rollback()

    skills_by_job = {}

    for row in skill_details:

        skills_by_job.setdefault(
            row["job_id"],
            []
        ).append({
            "skill_id": row["skill_id"],
            "skill_name": row["skill_name"]
        })

    for rank, row in enumerate(
        matches,
        start=1
    ):

        job_skills = skills_by_job.get(
            row["job_id"],
            []
        )

        row["match_rank"] = rank

        row["matched_skills"] = [
            skill

            for skill in job_skills

            if skill["skill_id"]
            in selected_id_set
        ]

        row["missing_skills"] = [
            skill

            for skill in job_skills

            if skill["skill_id"]
            not in selected_id_set
        ]

    match_distribution = [

        {
            "label": "0%",

            "job_count": int(
                summary["zero_match_jobs"]
            )
        },

        {
            "label": "Above 0% to below 50%",

            "job_count": int(
                summary["below_50_jobs"]
            )
        },

        {
            "label": "50% to below 75%",

            "job_count": int(
                summary["between_50_75_jobs"]
            )
        },

        {
            "label": "75% to below 100%",

            "job_count": int(
                summary["between_75_100_jobs"]
            )
        },

        {
            "label": "100%",

            "job_count": int(
                summary["full_match_jobs"]
            )
        }
    ]

    return {

        "total_jobs": int(
            summary["total_jobs"]
        ),

        "jobs_with_recorded_skills": int(
            summary["jobs_with_recorded_skills"]
        ),

        "jobs_without_recorded_skills": int(
            summary["jobs_without_recorded_skills"]
        ),

        "jobs_with_any_match": int(
            summary["jobs_with_any_match"]
        ),

        "full_match_jobs": int(
            summary["full_match_jobs"]
        ),

        "qualifying_jobs": int(
            summary["qualifying_jobs"]
        ),

        "average_match_percentage": (
            summary["average_match_percentage"]
        ),

        "min_match_percentage": (
            request.min_match_percentage
        ),

        "selected_skills": selected_skills,

        "match_distribution": (
            match_distribution
        ),

        "matches": matches
    }
    
def get_skill_gap_analysis(
    request: SkillGapRequest
):

    where_clause, params = build_job_filter(request)

    selected_id_set = set(
        request.selected_skill_ids
    )

    skill_params = {
        f"gap_skill_{index}": skill_id

        for index, skill_id in enumerate(
            request.selected_skill_ids
        )
    }

    placeholders = ", ".join(
        f":{name}"
        for name in skill_params
    )

    query_params = {
        **params,
        **skill_params,

        "target_percentage": (
            request.min_match_percentage
        ),

        "top_n": request.top_n,

        "min_skill_jobs": request.min_skill_jobs
    }

    selected_skills_query = f"""
        SELECT
            skill_id,
            skill_name

        FROM skills

        WHERE skill_id IN (
            {placeholders}
        )

        ORDER BY skill_name, skill_id
    """

    base_cte = f"""
        WITH filtered_jobs AS (
            SELECT
                j.job_id

            FROM job_postings j

            {where_clause}
        ),

        job_skill_counts AS (
            SELECT
                f.job_id,

                COUNT(
                    js.skill_id
                ) AS recorded_skill_count,

                COUNT(
                    CASE
                        WHEN js.skill_id IN (
                            {placeholders}
                        )

                        THEN 1
                    END
                ) AS matched_skill_count

            FROM filtered_jobs f

            LEFT JOIN job_skills js

                ON f.job_id = js.job_id

            GROUP BY f.job_id
        )
    """

    summary_query = base_cte + """
        SELECT
            COUNT(*) AS total_jobs,

            COUNT(
                CASE
                    WHEN recorded_skill_count > 0
                    THEN 1
                END
            ) AS jobs_with_recorded_skills,

            COUNT(
                CASE
                    WHEN recorded_skill_count = 0
                    THEN 1
                END
            ) AS jobs_without_recorded_skills,

            COUNT(
                CASE
                    WHEN matched_skill_count > 0
                    THEN 1
                END
            ) AS jobs_with_any_match,

            COUNT(
                CASE
                    WHEN recorded_skill_count > 0

                    AND 100.0 * matched_skill_count
                        >= :target_percentage
                        * recorded_skill_count

                    THEN 1
                END
            ) AS current_qualifying_jobs,

            AVG(
                100.0 * matched_skill_count

                / NULLIF(
                    recorded_skill_count,
                    0
                )
            ) AS current_average_match_percentage

        FROM job_skill_counts
    """

    sort_options = {

        "demand": "jobs_requiring_skill DESC",

        "match_gain": "total_score_gain DESC",

        "threshold_gain": (
            "newly_reaching_threshold_jobs DESC"
        )
    }

    sort_expression = sort_options[
        request.sort_by
    ]

    gap_query = base_cte + f"""
        , gap_counts AS (
            SELECT
                js.skill_id,

                COUNT(*) AS jobs_requiring_skill,

                COUNT(
                    CASE
                        WHEN sc.matched_skill_count > 0

                        THEN 1
                    END
                ) AS affected_jobs_with_existing_match,

                COUNT(
                    CASE
                        WHEN sc.recorded_skill_count > 0

                        AND 100.0
                            * sc.matched_skill_count
                            < :target_percentage
                            * sc.recorded_skill_count

                        AND 100.0
                            * (sc.matched_skill_count + 1)
                            >= :target_percentage
                            * sc.recorded_skill_count

                        THEN 1
                    END
                ) AS newly_reaching_threshold_jobs,

                COUNT(
                    CASE
                        WHEN sc.matched_skill_count + 1

                            = sc.recorded_skill_count

                        THEN 1
                    END
                ) AS newly_full_match_jobs,

                SUM(
                    100.0 / NULLIF(
                        sc.recorded_skill_count,
                        0
                    )
                ) AS total_score_gain

            FROM job_skill_counts sc

            JOIN job_skills js

                ON sc.job_id = js.job_id

            WHERE js.skill_id NOT IN (
                {placeholders}
            )

            GROUP BY js.skill_id

            HAVING COUNT(*) >= :min_skill_jobs
        )

        SELECT
            g.*,

            s.skill_name,

            COUNT(*) OVER ()
                AS qualifying_skill_labels

        FROM gap_counts g

        JOIN skills s

            ON g.skill_id = s.skill_id

        ORDER BY

            {sort_expression},

            jobs_requiring_skill DESC,

            s.skill_name,

            g.skill_id

        LIMIT :top_n
    """

    with engine.connect() as connection:

        try:

            connection.exec_driver_sql(
                ANALYTICS_BEGIN_SQL
            ).close()

            selected_skills = [
                dict(row)

                for row in connection.execute(
                    text(selected_skills_query),

                    skill_params

                ).mappings().all()
            ]

            found_ids = {
                row["skill_id"]
                for row in selected_skills
            }

            unknown_ids = sorted(
                selected_id_set - found_ids
            )

            if unknown_ids:

                raise UnknownSkillsError(
                    unknown_ids
                )

            summary = dict(
                connection.execute(
                    text(summary_query),

                    query_params

                ).mappings().one()
            )

            rows = [
                dict(row)

                for row in connection.execute(
                    text(gap_query),

                    query_params

                ).mappings().all()
            ]

        finally:

            connection.rollback()

    total_jobs = int(
        summary["total_jobs"]
    )

    scored_jobs = int(
        summary["jobs_with_recorded_skills"]
    )

    current_qualifying_jobs = int(
        summary["current_qualifying_jobs"]
    )

    current_average = (
        float(
            summary["current_average_match_percentage"]
        )

        if summary[
            "current_average_match_percentage"
        ] is not None

        else None
    )

    qualifying_skill_labels = (
        int(rows[0]["qualifying_skill_labels"])
        if rows
        else 0
    )

    recommendations = []

    for rank, row in enumerate(
        rows,
        start=1
    ):

        demand_count = int(
            row["jobs_requiring_skill"]
        )

        newly_qualifying = int(
            row["newly_reaching_threshold_jobs"]
        )

        average_gain = (
            float(row["total_score_gain"])
            / scored_jobs

            if scored_jobs > 0

            else 0
        )

        recommendations.append({

            "priority_rank": rank,

            "skill_id": row["skill_id"],

            "skill_name": row["skill_name"],

            "jobs_requiring_skill": demand_count,

            "demand_percentage": round(
                100.0 * demand_count / total_jobs,
                2
            ),

            "affected_jobs_with_existing_match": int(
                row["affected_jobs_with_existing_match"]
            ),

            "newly_reaching_threshold_jobs": (
                newly_qualifying
            ),

            "newly_full_match_jobs": int(
                row["newly_full_match_jobs"]
            ),

            "potential_average_gain_pp": round(
                average_gain,
                2
            ),

            "potential_average_match_percentage": round(
                (current_average or 0) + average_gain,
                2
            ),

            "potential_qualifying_jobs": (
                current_qualifying_jobs
                + newly_qualifying
            )
        })

    return {

        "total_jobs": total_jobs,

        "jobs_with_recorded_skills": scored_jobs,

        "jobs_without_recorded_skills": int(
            summary["jobs_without_recorded_skills"]
        ),

        "jobs_with_any_match": int(
            summary["jobs_with_any_match"]
        ),

        "current_qualifying_jobs": (
            current_qualifying_jobs
        ),

        "current_average_match_percentage": (
            round(current_average, 2)

            if current_average is not None

            else None
        ),

        "target_match_percentage": (
            request.min_match_percentage
        ),

        "qualifying_skill_labels": (
            qualifying_skill_labels
        ),

        "min_skill_jobs": (
            request.min_skill_jobs
        ),

        "sort_by": request.sort_by,

        "selected_skills": selected_skills,

        "recommendations": recommendations
    }