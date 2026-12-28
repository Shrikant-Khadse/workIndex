
-- =====================================================
-- PROJECT: FRESHERHIRE INTELLIGENCE
-- MODULE: ADVANCED SQL BUSINESS ANALYTICS
-- DATABASE: MySQL 8.0
-- =====================================================

USE fresherhire_db;


-- =====================================================
-- MODULE 1: DASHBOARD KPI ANALYTICS
-- =====================================================


-- QUERY 01: Total job market size

SELECT
    COUNT(*) AS total_job_postings
FROM job_postings;


-- QUERY 02: Database coverage

SELECT
    (SELECT COUNT(*) FROM job_postings)
        AS total_jobs,

    (SELECT COUNT(*) FROM companies)
        AS distinct_company_labels,

    (SELECT COUNT(*) FROM roles)
        AS role_categories,

    (SELECT COUNT(*) FROM locations)
        AS unique_locations,

    (SELECT COUNT(*) FROM skills)
        AS unique_skills,

    (SELECT COUNT(*) FROM job_skills)
        AS total_skill_relationships;


-- QUERY 03: Fresher opportunity percentage

SELECT
    COUNT(*) AS total_jobs,

    SUM(is_fresher_friendly = 1)
        AS fresher_eligible_jobs,

    ROUND(
        100.0 * SUM(is_fresher_friendly = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_opportunity_percentage

FROM job_postings;


-- QUERY 04: Early-career opportunity percentage

SELECT
    COUNT(*) AS total_jobs,

    SUM(is_early_career = 1)
        AS early_career_jobs,

    ROUND(
        100.0 * SUM(is_early_career = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS early_career_percentage

FROM job_postings;


-- QUERY 05: Salary transparency and coverage

SELECT
    COUNT(*) AS total_jobs,

    SUM(salary_valid = 1)
        AS valid_salary_jobs,

    SUM(salary_valid = 0)
        AS jobs_without_valid_salary_range,

    ROUND(
        100.0 * SUM(salary_valid = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS valid_salary_percentage

FROM job_postings;


-- QUERY 06: Advertised salary statistics
-- Only valid annual salary ranges are included.

SELECT
    COUNT(*) AS salary_sample_size,

    ROUND(
        MIN(salary_midpoint_lpa), 2
    ) AS minimum_salary_midpoint_lpa,

    ROUND(
        MAX(salary_midpoint_lpa), 2
    ) AS maximum_salary_midpoint_lpa,

    ROUND(
        AVG(salary_midpoint_lpa), 2
    ) AS average_salary_midpoint_lpa

FROM job_postings

WHERE salary_valid = 1;


-- QUERY 07: Median advertised salary
-- Uses CTE and window functions.

WITH ranked_salaries AS (

    SELECT
        salary_midpoint_lpa,

        ROW_NUMBER() OVER (
            ORDER BY salary_midpoint_lpa
        ) AS row_num,

        COUNT(*) OVER () AS total_rows

    FROM job_postings

    WHERE salary_valid = 1
      AND salary_midpoint_lpa IS NOT NULL

)

SELECT
    ROUND(
        AVG(salary_midpoint_lpa), 2
    ) AS median_salary_midpoint_lpa

FROM ranked_salaries

WHERE row_num IN (
    FLOOR((total_rows + 1) / 2),
    FLOOR((total_rows + 2) / 2)
);


-- QUERY 08: Work mode distribution

SELECT
    COALESCE(work_mode, 'Unknown') AS work_mode,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM job_postings

GROUP BY COALESCE(work_mode, 'Unknown')

ORDER BY total_jobs DESC;


-- QUERY 09: Experience data availability

SELECT
    CASE
        WHEN experience_known = 1
            THEN 'Known Experience'
        ELSE 'Unknown Experience'
    END AS experience_status,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM job_postings

GROUP BY experience_status;


-- QUERY 10: Consolidated dashboard KPIs
-- This query will later support our dashboard API.

WITH market_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        COUNT(DISTINCT company_id)
            AS company_labels,

        COUNT(DISTINCT role_id)
            AS role_categories,

        COUNT(DISTINCT location_id)
            AS locations,

        SUM(is_fresher_friendly = 1)
            AS fresher_jobs,

        SUM(is_early_career = 1)
            AS early_career_jobs,

        SUM(experience_known = 0)
            AS unknown_experience_jobs,

        SUM(salary_valid = 1)
            AS valid_salary_jobs,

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
                THEN 1 ELSE 0
            END
        ) AS remote_jobs,

        SUM(
            CASE
                WHEN work_mode = 'Hybrid'
                THEN 1 ELSE 0
            END
        ) AS hybrid_jobs,

        SUM(
            CASE
                WHEN work_mode = 'On-site'
                THEN 1 ELSE 0
            END
        ) AS onsite_jobs

    FROM job_postings

)

SELECT
    market_summary.*,

    ROUND(
        100.0 * fresher_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS fresher_percentage,

    ROUND(
        100.0 * early_career_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS early_career_percentage,

    ROUND(
        100.0 * valid_salary_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS valid_salary_percentage

FROM market_summary;


-- END OF MODULE 1

-- =====================================================
-- MODULE 2: ROLE INTELLIGENCE ANALYTICS
-- =====================================================


-- QUERY 11: Role-wise job demand and market share

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    ROUND(
        100.0 * COUNT(j.job_id)
        / NULLIF(SUM(COUNT(j.job_id)) OVER (), 0),
        2
    ) AS market_share_percentage

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

GROUP BY r.role_id, r.role_name

ORDER BY total_jobs DESC;


-- QUERY 12: Role-wise fresher opportunities

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    SUM(j.is_fresher_friendly = 1)
        AS fresher_jobs,

    ROUND(
        100.0 * SUM(j.is_fresher_friendly = 1)
        / NULLIF(COUNT(j.job_id), 0),
        2
    ) AS fresher_percentage

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

GROUP BY r.role_id, r.role_name

ORDER BY fresher_jobs DESC;


-- QUERY 13: Role-wise early-career opportunities

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    SUM(j.is_early_career = 1)
        AS early_career_jobs,

    ROUND(
        100.0 * SUM(j.is_early_career = 1)
        / NULLIF(COUNT(j.job_id), 0),
        2
    ) AS early_career_percentage

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

GROUP BY r.role_id, r.role_name

ORDER BY early_career_jobs DESC;


-- QUERY 14: Role-wise advertised salary statistics

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    SUM(j.salary_valid = 1)
        AS valid_salary_jobs,

    ROUND(
        100.0 * SUM(j.salary_valid = 1)
        / NULLIF(COUNT(j.job_id), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE
                WHEN j.salary_valid = 1
                THEN j.salary_midpoint_lpa
            END
        ), 2
    ) AS average_salary_lpa

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

GROUP BY r.role_id, r.role_name

ORDER BY average_salary_lpa DESC;


-- QUERY 15: Median salary by role
-- CTE and partitioned window functions

WITH ranked_salaries AS (

    SELECT
        r.role_name,

        j.salary_midpoint_lpa,

        ROW_NUMBER() OVER (
            PARTITION BY r.role_id
            ORDER BY j.salary_midpoint_lpa
        ) AS row_num,

        COUNT(*) OVER (
            PARTITION BY r.role_id
        ) AS total_rows

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE j.salary_valid = 1
      AND j.salary_midpoint_lpa IS NOT NULL

)

SELECT
    role_name,

    MAX(total_rows) AS salary_sample_size,

    ROUND(
        AVG(salary_midpoint_lpa), 2
    ) AS median_salary_lpa

FROM ranked_salaries

WHERE row_num IN (
    FLOOR((total_rows + 1) / 2),
    FLOOR((total_rows + 2) / 2)
)

GROUP BY role_name

ORDER BY median_salary_lpa DESC;


-- QUERY 16: Role-wise work mode distribution

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    SUM(
        CASE WHEN j.work_mode = 'On-site'
        THEN 1 ELSE 0 END
    ) AS onsite_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Remote'
        THEN 1 ELSE 0 END
    ) AS remote_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Hybrid'
        THEN 1 ELSE 0 END
    ) AS hybrid_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.work_mode = 'Remote'
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(j.job_id), 0),
        2
    ) AS remote_percentage

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

GROUP BY r.role_id, r.role_name

ORDER BY remote_percentage DESC;


-- QUERY 17: Role-wise experience requirements

SELECT
    r.role_name,

    COALESCE(
        j.experience_tier, 'Unknown'
    ) AS experience_tier,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            SUM(COUNT(*)) OVER (
                PARTITION BY r.role_id
            ), 0
        ),
        2
    ) AS role_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

GROUP BY
    r.role_id,
    r.role_name,
    COALESCE(j.experience_tier, 'Unknown')

ORDER BY r.role_name, total_jobs DESC;


-- QUERY 18: Role demand and fresher accessibility ranking

WITH role_metrics AS (

    SELECT
        r.role_name,

        COUNT(j.job_id) AS total_jobs,

        SUM(j.is_fresher_friendly = 1)
            AS fresher_jobs,

        ROUND(
            100.0 * SUM(j.is_fresher_friendly = 1)
            / NULLIF(COUNT(j.job_id), 0),
            2
        ) AS fresher_percentage

    FROM roles r

    JOIN job_postings j
        ON r.role_id = j.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    role_metrics.*,

    DENSE_RANK() OVER (
        ORDER BY total_jobs DESC
    ) AS demand_rank,

    DENSE_RANK() OVER (
        ORDER BY fresher_jobs DESC
    ) AS fresher_volume_rank,

    DENSE_RANK() OVER (
        ORDER BY fresher_percentage DESC
    ) AS fresher_accessibility_rank

FROM role_metrics

ORDER BY demand_rank;


-- QUERY 19: Consolidated role intelligence
-- Future role card API data source

WITH role_summary AS (

    SELECT
        r.role_id,

        r.role_name,

        COUNT(j.job_id) AS total_jobs,

        COUNT(DISTINCT j.company_id)
            AS company_labels,

        COUNT(DISTINCT j.location_id)
            AS locations,

        SUM(j.is_fresher_friendly = 1)
            AS fresher_jobs,

        SUM(j.is_early_career = 1)
            AS early_career_jobs,

        SUM(j.experience_known = 0)
            AS unknown_experience_jobs,

        SUM(j.salary_valid = 1)
            AS valid_salary_jobs,

        ROUND(
            AVG(
                CASE
                    WHEN j.salary_valid = 1
                    THEN j.salary_midpoint_lpa
                END
            ), 2
        ) AS average_salary_lpa,

        SUM(
            CASE WHEN j.work_mode = 'Remote'
            THEN 1 ELSE 0 END
        ) AS remote_jobs,

        SUM(
            CASE WHEN j.work_mode = 'Hybrid'
            THEN 1 ELSE 0 END
        ) AS hybrid_jobs,

        SUM(
            CASE WHEN j.work_mode = 'On-site'
            THEN 1 ELSE 0 END
        ) AS onsite_jobs

    FROM roles r

    JOIN job_postings j
        ON r.role_id = j.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    role_summary.*,

    ROUND(
        100.0 * total_jobs
        / NULLIF(SUM(total_jobs) OVER (), 0),
        2
    ) AS market_share_percentage,

    ROUND(
        100.0 * fresher_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS fresher_percentage,

    ROUND(
        100.0 * early_career_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS early_career_percentage,

    ROUND(
        100.0 * valid_salary_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS salary_coverage_percentage,

    DENSE_RANK() OVER (
        ORDER BY total_jobs DESC
    ) AS demand_rank

FROM role_summary

ORDER BY demand_rank;


-- END OF MODULE 2

-- =====================================================
-- MODULE 3: FRESHER OPPORTUNITY ANALYTICS
-- =====================================================


-- QUERY 20: Fresher eligibility distribution

SELECT
    fresher_eligibility,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM job_postings

GROUP BY fresher_eligibility

ORDER BY total_jobs DESC;


-- QUERY 21: Mutually exclusive career segments
-- Prevents double counting of freshers and early-career jobs.

WITH career_segments AS (

    SELECT
        CASE

            WHEN experience_known = 0
                THEN 'Unknown Experience'

            WHEN experience_min_yrs = 0
                THEN 'Freshers - 0 Years'

            WHEN experience_min_yrs BETWEEN 1 AND 2
                THEN 'Junior - 1 to 2 Years'

            WHEN experience_min_yrs BETWEEN 3 AND 5
                THEN 'Mid-Level - 3 to 5 Years'

            WHEN experience_min_yrs BETWEEN 6 AND 8
                THEN 'Senior - 6 to 8 Years'

            WHEN experience_min_yrs >= 9
                THEN 'Experienced - 9+ Years'

            ELSE 'Other'

        END AS career_segment

    FROM job_postings

)

SELECT
    career_segment,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM career_segments

GROUP BY career_segment

ORDER BY total_jobs DESC;


-- QUERY 22: Contribution of each role to fresher demand

SELECT
    r.role_name,

    COUNT(*) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS fresher_market_share

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

WHERE j.is_fresher_friendly = 1

GROUP BY r.role_id, r.role_name

ORDER BY fresher_jobs DESC;


-- QUERY 23: Fresher opportunity by location

SELECT
    COALESCE(l.city_name, 'Unknown') AS city_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE
            WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0
        END
    ) AS fresher_jobs,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN j.is_fresher_friendly = 1
                THEN 1 ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_percentage

FROM job_postings j

LEFT JOIN locations l
    ON j.location_id = l.location_id

GROUP BY l.location_id, l.city_name

HAVING fresher_jobs > 0

ORDER BY fresher_jobs DESC, city_name

LIMIT 15;


-- QUERY 24: Fresher work mode distribution

SELECT
    COALESCE(work_mode, 'Unknown') AS work_mode,

    COUNT(*) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM job_postings

WHERE is_fresher_friendly = 1

GROUP BY COALESCE(work_mode, 'Unknown')

ORDER BY fresher_jobs DESC;


-- QUERY 25: Most demanded skills among freshers
-- Counts distinct job postings, not skill occurrences.

WITH fresher_total AS (

    SELECT
        COUNT(*) AS total_fresher_jobs

    FROM job_postings

    WHERE is_fresher_friendly = 1

)

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(DISTINCT j.job_id)
        / NULLIF(MAX(ft.total_fresher_jobs), 0),
        2
    ) AS demand_percentage

FROM job_postings j

JOIN job_skills js
    ON j.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

CROSS JOIN fresher_total ft

WHERE j.is_fresher_friendly = 1

GROUP BY s.skill_id, s.skill_name

ORDER BY fresher_jobs DESC, s.skill_name

LIMIT 20;


-- QUERY 26: Fresher salary benchmarking by role

SELECT
    r.role_name,

    COUNT(*) AS fresher_jobs,

    SUM(j.salary_valid = 1)
        AS valid_salary_jobs,

    ROUND(
        100.0 * SUM(j.salary_valid = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE
                WHEN j.salary_valid = 1
                THEN j.salary_midpoint_lpa
            END
        ), 2
    ) AS average_salary_lpa,

    CASE
        WHEN SUM(j.salary_valid = 1) = 0
            THEN 'No Valid Salary Data'

        WHEN SUM(j.salary_valid = 1) < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'
    END AS sample_status

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

WHERE j.is_fresher_friendly = 1

GROUP BY r.role_id, r.role_name

ORDER BY fresher_jobs DESC;


-- QUERY 27: Median advertised fresher salary by role

WITH ranked_fresher_salaries AS (

    SELECT
        r.role_name,

        j.salary_midpoint_lpa,

        ROW_NUMBER() OVER (
            PARTITION BY r.role_id
            ORDER BY j.salary_midpoint_lpa
        ) AS row_num,

        COUNT(*) OVER (
            PARTITION BY r.role_id
        ) AS total_rows

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE j.is_fresher_friendly = 1
      AND j.salary_valid = 1
      AND j.salary_midpoint_lpa IS NOT NULL

)

SELECT
    role_name,

    MAX(total_rows) AS salary_sample_size,

    ROUND(
        AVG(salary_midpoint_lpa), 2
    ) AS median_salary_lpa,

    CASE
        WHEN MAX(total_rows) < 30
            THEN 'Limited Sample'
        ELSE 'Larger Sample'
    END AS sample_status

FROM ranked_fresher_salaries

WHERE row_num IN (
    FLOOR((total_rows + 1) / 2),
    FLOOR((total_rows + 2) / 2)
)

GROUP BY role_name

ORDER BY median_salary_lpa DESC;


-- QUERY 28: Fresher opportunity company labels
-- Company labels are not independently verified employers.

SELECT
    c.company_name,

    COUNT(*) AS fresher_jobs,

    COUNT(DISTINCT j.role_id)
        AS role_categories,

    COUNT(DISTINCT j.location_id)
        AS locations

FROM job_postings j

JOIN companies c
    ON j.company_id = c.company_id

WHERE j.is_fresher_friendly = 1

GROUP BY c.company_id, c.company_name

ORDER BY fresher_jobs DESC, c.company_name

LIMIT 20;


-- QUERY 29: Experience barrier analysis by role

WITH role_experience AS (

    SELECT
        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE
                WHEN j.experience_known = 1
                 AND j.experience_min_yrs = 0
                THEN 1 ELSE 0
            END
        ) AS fresher_jobs,

        SUM(
            CASE
                WHEN j.experience_known = 1
                 AND j.experience_min_yrs > 0
                THEN 1 ELSE 0
            END
        ) AS experience_required_jobs,

        SUM(
            CASE
                WHEN j.experience_known = 0
                THEN 1 ELSE 0
            END
        ) AS unknown_experience_jobs

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    role_experience.*,

    ROUND(
        100.0 * experience_required_jobs
        / NULLIF(
            total_jobs - unknown_experience_jobs,
            0
        ),
        2
    ) AS experience_barrier_percentage

FROM role_experience

ORDER BY experience_barrier_percentage DESC;


-- QUERY 30: Consolidated fresher dashboard KPIs

WITH fresher_summary AS (

    SELECT
        COUNT(*) AS total_fresher_jobs,

        COUNT(DISTINCT company_id)
            AS company_labels,

        COUNT(DISTINCT role_id)
            AS role_categories,

        COUNT(DISTINCT location_id)
            AS locations,

        SUM(salary_valid = 1)
            AS valid_salary_jobs,

        ROUND(
            AVG(
                CASE
                    WHEN salary_valid = 1
                    THEN salary_midpoint_lpa
                END
            ), 2
        ) AS average_salary_lpa,

        SUM(
            CASE WHEN work_mode = 'Remote'
            THEN 1 ELSE 0 END
        ) AS remote_jobs,

        SUM(
            CASE WHEN work_mode = 'Hybrid'
            THEN 1 ELSE 0 END
        ) AS hybrid_jobs,

        SUM(
            CASE WHEN work_mode = 'On-site'
            THEN 1 ELSE 0 END
        ) AS onsite_jobs

    FROM job_postings

    WHERE is_fresher_friendly = 1

),

market_total AS (

    SELECT COUNT(*) AS total_jobs
    FROM job_postings

)

SELECT
    fs.*,

    ROUND(
        100.0 * fs.total_fresher_jobs
        / NULLIF(mt.total_jobs, 0),
        2
    ) AS fresher_market_percentage,

    ROUND(
        100.0 * fs.valid_salary_jobs
        / NULLIF(fs.total_fresher_jobs, 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        100.0 * fs.remote_jobs
        / NULLIF(fs.total_fresher_jobs, 0),
        2
    ) AS remote_percentage

FROM fresher_summary fs

CROSS JOIN market_total mt;


-- END OF MODULE 3

-- =====================================================
-- MODULE 4: SKILL INTELLIGENCE ANALYTICS
-- =====================================================


-- QUERY 31: Skill data coverage

SELECT
    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN skills_known = 1
        THEN 1 ELSE 0 END
    ) AS jobs_with_known_skills,

    SUM(
        CASE WHEN skills_known = 0
        THEN 1 ELSE 0 END
    ) AS jobs_with_unknown_skills,

    SUM(
        CASE WHEN skills_known IS NULL
        THEN 1 ELSE 0 END
    ) AS unclassified_skill_records,

    ROUND(
        100.0 * SUM(
            CASE WHEN skills_known = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS skill_data_coverage_percentage

FROM job_postings;


-- QUERY 32: Overall top 20 demanded skills

WITH market_total AS (

    SELECT COUNT(*) AS total_jobs
    FROM job_postings

)

SELECT
    s.skill_name,

    COUNT(DISTINCT js.job_id)
        AS jobs_requiring_skill,

    ROUND(
        100.0 * COUNT(DISTINCT js.job_id)
        / NULLIF(MAX(mt.total_jobs), 0),
        2
    ) AS demand_percentage

FROM skills s

JOIN job_skills js
    ON s.skill_id = js.skill_id

CROSS JOIN market_total mt

GROUP BY s.skill_id, s.skill_name

ORDER BY jobs_requiring_skill DESC, s.skill_name

LIMIT 20;


-- QUERY 33: Top 20 skills for Data Analyst roles

WITH role_total AS (

    SELECT COUNT(*) AS total_jobs

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE r.role_name = 'Data Analyst'

)

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id)
        AS total_jobs,

    ROUND(
        100.0 * COUNT(DISTINCT j.job_id)
        / NULLIF(MAX(rt.total_jobs), 0),
        2
    ) AS demand_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN job_skills js
    ON j.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

CROSS JOIN role_total rt

WHERE r.role_name = 'Data Analyst'

GROUP BY s.skill_id, s.skill_name

ORDER BY total_jobs DESC, s.skill_name

LIMIT 20;


-- QUERY 34: Top 10 skills for every role
-- Partitioned ranking using window functions.

WITH role_totals AS (
    SELECT role_id, COUNT(*) AS role_jobs
    FROM job_postings
    GROUP BY role_id
),
role_skill_counts AS (
    SELECT j.role_id, js.skill_id,
           COUNT(*) AS jobs_requiring_skill
    FROM job_postings j
    JOIN job_skills js ON j.job_id = js.job_id
    GROUP BY j.role_id, js.skill_id
),
ranked_skills AS (
    SELECT
        r.role_name,
        s.skill_name,
        rsc.jobs_requiring_skill,
        ROUND(
            100.0 * rsc.jobs_requiring_skill
            / NULLIF(rt.role_jobs, 0), 2
        ) AS demand_percentage,
        ROW_NUMBER() OVER (
            PARTITION BY rsc.role_id
            ORDER BY rsc.jobs_requiring_skill DESC,
                     s.skill_name, rsc.skill_id
        ) AS skill_rank
    FROM role_skill_counts rsc
    JOIN role_totals rt ON rsc.role_id = rt.role_id
    JOIN roles r ON rsc.role_id = r.role_id
    JOIN skills s ON rsc.skill_id = s.skill_id
)
SELECT
    role_name,
    skill_rank,
    skill_name,
    jobs_requiring_skill,
    demand_percentage
FROM ranked_skills
WHERE skill_rank <= 10
ORDER BY role_name, skill_rank;


-- QUERY 35: Top 20 skills for fresher Data Analysts

WITH fresher_role_total AS (

    SELECT COUNT(*) AS total_jobs

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE r.role_name = 'Data Analyst'
      AND j.is_fresher_friendly = 1

)

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id)
        AS fresher_jobs,

    ROUND(
        100.0 * COUNT(DISTINCT j.job_id)
        / NULLIF(MAX(ft.total_jobs), 0),
        2
    ) AS demand_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN job_skills js
    ON j.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

CROSS JOIN fresher_role_total ft

WHERE r.role_name = 'Data Analyst'
  AND j.is_fresher_friendly = 1

GROUP BY s.skill_id, s.skill_name

ORDER BY fresher_jobs DESC, s.skill_name

LIMIT 20;


-- QUERY 36: Fresher vs experienced skill demand
-- Experienced group: minimum experience above 2 years.
-- Junior postings and unknown experience are excluded.

WITH segment_totals AS (

    SELECT
        SUM(
            CASE WHEN is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_total,

        SUM(
            CASE WHEN experience_known = 1
                   AND experience_min_yrs > 2
            THEN 1 ELSE 0 END
        ) AS experienced_total

    FROM job_postings

),

skill_segments AS (

    SELECT
        s.skill_id,

        s.skill_name,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(
            CASE WHEN j.experience_known = 1
                   AND j.experience_min_yrs > 2
            THEN 1 ELSE 0 END
        ) AS experienced_jobs

    FROM skills s

    JOIN job_skills js
        ON s.skill_id = js.skill_id

    JOIN job_postings j
        ON js.job_id = j.job_id

    GROUP BY s.skill_id, s.skill_name

),

skill_rates AS (

    SELECT
        ss.*,

        ROUND(
            100.0 * ss.fresher_jobs
            / NULLIF(st.fresher_total, 0),
            2
        ) AS fresher_demand_percentage,

        ROUND(
            100.0 * ss.experienced_jobs
            / NULLIF(st.experienced_total, 0),
            2
        ) AS experienced_demand_percentage

    FROM skill_segments ss

    CROSS JOIN segment_totals st

    WHERE ss.fresher_jobs >= 10

)

SELECT
    skill_name,

    fresher_jobs,

    experienced_jobs,

    fresher_demand_percentage,

    experienced_demand_percentage,

    ROUND(
        fresher_demand_percentage -
        experienced_demand_percentage,
        2
    ) AS demand_difference_pp

FROM skill_rates

ORDER BY fresher_jobs DESC, skill_name

LIMIT 25;


-- QUERY 37: Transferable skills across roles

WITH skill_totals AS (
    SELECT
        js.skill_id,
        COUNT(DISTINCT j.role_id) AS role_coverage,
        COUNT(*) AS total_jobs
    FROM job_skills js
    JOIN job_postings j ON js.job_id = j.job_id
    GROUP BY js.skill_id
    HAVING COUNT(DISTINCT j.role_id) >= 3
       AND COUNT(*) >= 30
)
SELECT
    s.skill_name,
    st.role_coverage,
    st.total_jobs,
    ROUND(
        100.0 * st.role_coverage
        / NULLIF((SELECT COUNT(*) FROM roles), 0), 2
    ) AS role_coverage_percentage
FROM skill_totals st
JOIN skills s ON st.skill_id = s.skill_id
ORDER BY
    role_coverage DESC,
    total_jobs DESC,
    s.skill_name
LIMIT 25;


-- QUERY 38: Salary association by skill
-- Association does not imply a causal salary premium.

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id)
        AS valid_salary_jobs,

    ROUND(
        AVG(j.salary_midpoint_lpa), 2
    ) AS average_salary_lpa,

    ROUND(
        MIN(j.salary_midpoint_lpa), 2
    ) AS minimum_salary_midpoint_lpa,

    ROUND(
        MAX(j.salary_midpoint_lpa), 2
    ) AS maximum_salary_midpoint_lpa

FROM skills s

JOIN job_skills js
    ON s.skill_id = js.skill_id

JOIN job_postings j
    ON js.job_id = j.job_id

WHERE j.salary_valid = 1

GROUP BY s.skill_id, s.skill_name

HAVING COUNT(DISTINCT j.job_id) >= 30

ORDER BY average_salary_lpa DESC, s.skill_name

LIMIT 20;


-- QUERY 39: Fresher Data Analyst skill salary association

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id)
        AS salary_sample_size,

    ROUND(
        AVG(j.salary_midpoint_lpa), 2
    ) AS average_salary_lpa,

    CASE

        WHEN COUNT(DISTINCT j.job_id) < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'

    END AS sample_status

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN job_skills js
    ON j.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

WHERE r.role_name = 'Data Analyst'
  AND j.is_fresher_friendly = 1
  AND j.salary_valid = 1

GROUP BY s.skill_id, s.skill_name

HAVING COUNT(DISTINCT j.job_id) >= 5

ORDER BY salary_sample_size DESC, s.skill_name

LIMIT 20;


-- QUERY 40: Average listed skills by role

WITH job_skill_counts AS (

    SELECT
        job_id,

        COUNT(*) AS actual_skill_count

    FROM job_skills

    GROUP BY job_id

)

SELECT
    r.role_name,

    COUNT(j.job_id) AS total_jobs,

    SUM(
        CASE WHEN j.skills_known = 1
        THEN 1 ELSE 0 END
    ) AS jobs_with_known_skills,

    ROUND(
        AVG(
            CASE WHEN j.skills_known = 1
            THEN COALESCE(jsc.actual_skill_count, 0)
            END
        ), 2
    ) AS average_listed_skills,

    MAX(jsc.actual_skill_count)
        AS maximum_listed_skills

FROM roles r

JOIN job_postings j
    ON r.role_id = j.role_id

LEFT JOIN job_skill_counts jsc
    ON j.job_id = jsc.job_id

GROUP BY r.role_id, r.role_name

ORDER BY average_listed_skills DESC;


-- QUERY 41: Selected Data Analyst core skill coverage
-- Exact normalized labels, not semantic synonym matching.

SELECT
    s.skill_name,

    COUNT(DISTINCT j.job_id)
        AS total_data_analyst_jobs,

    COUNT(
        DISTINCT CASE
            WHEN j.is_fresher_friendly = 1
            THEN j.job_id
        END
    ) AS fresher_jobs,

    COUNT(
        DISTINCT CASE
            WHEN j.is_early_career = 1
            THEN j.job_id
        END
    ) AS early_career_jobs

FROM skills s

LEFT JOIN job_skills js
    ON s.skill_id = js.skill_id

LEFT JOIN job_postings j
    ON js.job_id = j.job_id
   AND j.role_id = (
       SELECT role_id
       FROM roles
       WHERE role_name = 'Data Analyst'
   )

WHERE s.skill_name IN (
    'SQL',
    'Python',
    'Excel',
    'Power BI',
    'Tableau',
    'Data Analysis',
    'Data Visualization',
    'Statistics',
    'Machine Learning'
)

GROUP BY s.skill_id, s.skill_name

ORDER BY fresher_jobs DESC, s.skill_name;


-- QUERY 42: Consolidated skill dashboard KPIs

WITH job_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN skills_known = 1
            THEN 1 ELSE 0 END
        ) AS jobs_with_known_skills

    FROM job_postings

),

skill_summary AS (

    SELECT
        COUNT(*) AS total_skill_relationships,

        COUNT(DISTINCT skill_id)
            AS active_skill_labels,

        COUNT(DISTINCT job_id)
            AS jobs_with_skill_relationships

    FROM job_skills

)

SELECT
    j.total_jobs,

    j.jobs_with_known_skills,

    s.active_skill_labels,

    s.total_skill_relationships,

    s.jobs_with_skill_relationships,

    ROUND(
        100.0 * j.jobs_with_known_skills
        / NULLIF(j.total_jobs, 0),
        2
    ) AS skill_data_coverage_percentage,

    ROUND(
        s.total_skill_relationships
        / NULLIF(
            s.jobs_with_skill_relationships, 0
        ),
        2
    ) AS average_skills_per_known_job

FROM job_summary j

CROSS JOIN skill_summary s;


-- END OF MODULE 4

-- =====================================================
-- MODULE 5: SALARY INTELLIGENCE ANALYTICS
-- =====================================================


-- QUERY 43: Salary transparency and data availability

SELECT
    salary_status,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            (SELECT COUNT(*) FROM job_postings), 0
        ),
        2
    ) AS percentage_share

FROM job_postings

GROUP BY salary_status

ORDER BY total_jobs DESC;


-- QUERY 44: Salary midpoint distribution
-- Only validated annual salary ranges are included.

WITH salary_bands AS (

    SELECT
        job_id,

        CASE
            WHEN salary_midpoint_lpa < 3
                THEN 'Below 3 LPA'

            WHEN salary_midpoint_lpa < 5
                THEN '3 to Below 5 LPA'

            WHEN salary_midpoint_lpa < 10
                THEN '5 to Below 10 LPA'

            WHEN salary_midpoint_lpa < 15
                THEN '10 to Below 15 LPA'

            WHEN salary_midpoint_lpa < 20
                THEN '15 to Below 20 LPA'

            WHEN salary_midpoint_lpa < 30
                THEN '20 to Below 30 LPA'

            ELSE '30+ LPA'

        END AS salary_band,

        CASE
            WHEN salary_midpoint_lpa < 3 THEN 1
            WHEN salary_midpoint_lpa < 5 THEN 2
            WHEN salary_midpoint_lpa < 10 THEN 3
            WHEN salary_midpoint_lpa < 15 THEN 4
            WHEN salary_midpoint_lpa < 20 THEN 5
            WHEN salary_midpoint_lpa < 30 THEN 6
            ELSE 7
        END AS band_order

    FROM job_postings

    WHERE salary_valid = 1

)

SELECT
    salary_band,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            (SELECT COUNT(*) FROM salary_bands), 0
        ),
        2
    ) AS percentage_share

FROM salary_bands

GROUP BY salary_band, band_order

ORDER BY band_order;


-- QUERY 45: Overall salary quartiles
-- Continuous percentile calculation using interpolation.

WITH ranked_salaries AS (

    SELECT
        salary_midpoint_lpa AS salary,

        ROW_NUMBER() OVER (
            ORDER BY salary_midpoint_lpa, job_id
        ) AS rn,

        COUNT(*) OVER () AS sample_size

    FROM job_postings

    WHERE salary_valid = 1

),

percentile_targets AS (

    SELECT 0.25 AS percentile_value

    UNION ALL

    SELECT 0.50

    UNION ALL

    SELECT 0.75

),

percentile_positions AS (

    SELECT
        p.percentile_value,

        1 + (MAX(r.sample_size) - 1)
            * p.percentile_value AS target_position

    FROM percentile_targets p

    CROSS JOIN ranked_salaries r

    GROUP BY p.percentile_value

),

percentile_bounds AS (

    SELECT
        p.percentile_value,

        p.target_position,

        MAX(
            CASE
                WHEN r.rn = FLOOR(p.target_position)
                THEN r.salary
            END
        ) AS lower_salary,

        MAX(
            CASE
                WHEN r.rn = CEIL(p.target_position)
                THEN r.salary
            END
        ) AS upper_salary

    FROM percentile_positions p

    JOIN ranked_salaries r
        ON r.rn IN (
            FLOOR(p.target_position),
            CEIL(p.target_position)
        )

    GROUP BY
        p.percentile_value,
        p.target_position

)

SELECT
    CASE
        WHEN percentile_value = 0.25 THEN 'Q1 - 25th Percentile'
        WHEN percentile_value = 0.50 THEN 'Q2 - Median'
        WHEN percentile_value = 0.75 THEN 'Q3 - 75th Percentile'
    END AS salary_percentile,

    ROUND(
        lower_salary
        + (target_position - FLOOR(target_position))
        * (upper_salary - lower_salary),
        2
    ) AS salary_lpa

FROM percentile_bounds

ORDER BY percentile_value;


-- QUERY 46: Experience-wise salary benchmarking

SELECT
    experience_tier,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN salary_valid = 1
        THEN 1 ELSE 0 END
    ) AS valid_salary_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN salary_valid = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ),
        2
    ) AS average_salary_lpa,

    MIN(
        CASE WHEN salary_valid = 1
        THEN salary_midpoint_lpa END
    ) AS minimum_salary_midpoint_lpa,

    MAX(
        CASE WHEN salary_valid = 1
        THEN salary_midpoint_lpa END
    ) AS maximum_salary_midpoint_lpa

FROM job_postings

GROUP BY experience_tier

ORDER BY CASE experience_tier
    WHEN 'Fresher' THEN 1
    WHEN 'Junior (1-2 Yrs)' THEN 2
    WHEN 'Mid (3-5 Yrs)' THEN 3
    WHEN 'Senior (6-8 Yrs)' THEN 4
    WHEN 'Experienced (9+ Yrs)' THEN 5
    ELSE 6
END;


-- QUERY 47: Role and experience salary matrix

SELECT
    r.role_name,

    j.experience_tier,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.salary_valid = 1
        THEN 1 ELSE 0 END
    ) AS salary_sample_size,

    ROUND(
        AVG(
            CASE WHEN j.salary_valid = 1
            THEN j.salary_midpoint_lpa END
        ),
        2
    ) AS average_salary_lpa,

    CASE
        WHEN SUM(j.salary_valid = 1) = 0
            THEN 'No Valid Salary Data'

        WHEN SUM(j.salary_valid = 1) < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'

    END AS sample_status

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

GROUP BY
    r.role_id,
    r.role_name,
    j.experience_tier

ORDER BY
    r.role_name,

    CASE j.experience_tier
        WHEN 'Fresher' THEN 1
        WHEN 'Junior (1-2 Yrs)' THEN 2
        WHEN 'Mid (3-5 Yrs)' THEN 3
        WHEN 'Senior (6-8 Yrs)' THEN 4
        WHEN 'Experienced (9+ Yrs)' THEN 5
        ELSE 6
    END;


-- QUERY 48: Salary benchmarking by work mode

SELECT
    work_mode,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN salary_valid = 1
        THEN 1 ELSE 0 END
    ) AS salary_sample_size,

    ROUND(
        100.0 * SUM(
            CASE WHEN salary_valid = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ),
        2
    ) AS average_salary_lpa

FROM job_postings

GROUP BY work_mode

ORDER BY average_salary_lpa DESC;


-- QUERY 49: Geographic salary benchmarking
-- Remote location labels are excluded.
-- Minimum 30 valid salary observations.

SELECT
    l.city_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.salary_valid = 1
        THEN 1 ELSE 0 END
    ) AS salary_sample_size,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.salary_valid = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE WHEN j.salary_valid = 1
            THEN j.salary_midpoint_lpa END
        ),
        2
    ) AS average_salary_lpa

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

WHERE l.city_name <> 'Remote'

GROUP BY l.location_id, l.city_name

HAVING SUM(j.salary_valid = 1) >= 30

ORDER BY average_salary_lpa DESC;


-- QUERY 50: Advertised salary range width by role

SELECT
    r.role_name,

    COUNT(*) AS salary_sample_size,

    ROUND(
        AVG(j.salary_min_lpa), 2
    ) AS average_advertised_minimum_lpa,

    ROUND(
        AVG(j.salary_max_lpa), 2
    ) AS average_advertised_maximum_lpa,

    ROUND(
        AVG(j.salary_max_lpa - j.salary_min_lpa),
        2
    ) AS average_salary_range_width_lpa,

    ROUND(
        AVG(
            100.0
            * (j.salary_max_lpa - j.salary_min_lpa)
            / NULLIF(j.salary_min_lpa, 0)
        ),
        2
    ) AS average_range_width_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

WHERE j.salary_valid = 1

GROUP BY r.role_id, r.role_name

ORDER BY average_salary_range_width_lpa DESC;


-- QUERY 51: Role-wise salary quartiles
-- Suitable for future salary box plot visualization.

WITH ranked_salaries AS (

    SELECT
        r.role_id,

        r.role_name,

        j.salary_midpoint_lpa AS salary,

        ROW_NUMBER() OVER (
            PARTITION BY r.role_id
            ORDER BY j.salary_midpoint_lpa, j.job_id
        ) AS rn,

        COUNT(*) OVER (
            PARTITION BY r.role_id
        ) AS sample_size

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE j.salary_valid = 1

),

percentiles AS (

    SELECT 0.25 AS p

    UNION ALL

    SELECT 0.50

    UNION ALL

    SELECT 0.75

),

role_statistics AS (

    SELECT
        role_id,
        role_name,
        MAX(sample_size) AS sample_size,
        MIN(salary) AS minimum_salary,
        MAX(salary) AS maximum_salary

    FROM ranked_salaries

    GROUP BY role_id, role_name

),

positions AS (

    SELECT
        rs.role_id,

        p.p,

        1 + (rs.sample_size - 1) * p.p
            AS target_position

    FROM role_statistics rs

    CROSS JOIN percentiles p

),

bounds AS (

    SELECT
        p.role_id,

        p.p,

        p.target_position,

        MAX(
            CASE
                WHEN r.rn = FLOOR(p.target_position)
                THEN r.salary
            END
        ) AS lower_salary,

        MAX(
            CASE
                WHEN r.rn = CEIL(p.target_position)
                THEN r.salary
            END
        ) AS upper_salary

    FROM positions p

    JOIN ranked_salaries r
        ON p.role_id = r.role_id

       AND r.rn IN (
           FLOOR(p.target_position),
           CEIL(p.target_position)
       )

    GROUP BY
        p.role_id,
        p.p,
        p.target_position

),

quartiles AS (

    SELECT
        role_id,

        p,

        lower_salary
        + (target_position - FLOOR(target_position))
        * (upper_salary - lower_salary)
            AS percentile_salary

    FROM bounds

)

SELECT
    rs.role_name,

    rs.sample_size,

    rs.minimum_salary AS minimum_lpa,

    ROUND(
        MAX(
            CASE WHEN q.p = 0.25
            THEN q.percentile_salary END
        ), 2
    ) AS q1_lpa,

    ROUND(
        MAX(
            CASE WHEN q.p = 0.50
            THEN q.percentile_salary END
        ), 2
    ) AS median_lpa,

    ROUND(
        MAX(
            CASE WHEN q.p = 0.75
            THEN q.percentile_salary END
        ), 2
    ) AS q3_lpa,

    rs.maximum_salary AS maximum_lpa

FROM role_statistics rs

JOIN quartiles q
    ON rs.role_id = q.role_id

GROUP BY
    rs.role_id,
    rs.role_name,
    rs.sample_size,
    rs.minimum_salary,
    rs.maximum_salary

ORDER BY median_lpa DESC;


-- QUERY 52: Consolidated salary dashboard KPIs

WITH salary_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN salary_valid = 1
            THEN 1 ELSE 0 END
        ) AS valid_salary_jobs,

        ROUND(
            AVG(
                CASE WHEN salary_valid = 1
                THEN salary_midpoint_lpa END
            ), 2
        ) AS average_salary_lpa,

        MIN(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ) AS minimum_salary_midpoint_lpa,

        MAX(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ) AS maximum_salary_midpoint_lpa,

        SUM(
            CASE WHEN is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(
            CASE WHEN is_fresher_friendly = 1
                   AND salary_valid = 1
            THEN 1 ELSE 0 END
        ) AS fresher_salary_sample_size,

        ROUND(
            AVG(
                CASE WHEN is_fresher_friendly = 1
                       AND salary_valid = 1
                THEN salary_midpoint_lpa END
            ), 2
        ) AS average_fresher_salary_lpa

    FROM job_postings

),

ranked_salaries AS (

    SELECT
        salary_midpoint_lpa,

        ROW_NUMBER() OVER (
            ORDER BY salary_midpoint_lpa, job_id
        ) AS rn,

        COUNT(*) OVER () AS sample_size

    FROM job_postings

    WHERE salary_valid = 1

),

median_summary AS (

    SELECT
        ROUND(
            AVG(salary_midpoint_lpa), 2
        ) AS median_salary_lpa

    FROM ranked_salaries

    WHERE rn IN (
        FLOOR((sample_size + 1) / 2),
        CEIL((sample_size + 1) / 2)
    )

)

SELECT
    s.total_jobs,

    s.valid_salary_jobs,

    s.total_jobs - s.valid_salary_jobs
        AS jobs_without_valid_salary,

    ROUND(
        100.0 * s.valid_salary_jobs
        / NULLIF(s.total_jobs, 0),
        2
    ) AS salary_coverage_percentage,

    s.average_salary_lpa,

    m.median_salary_lpa,

    s.minimum_salary_midpoint_lpa,

    s.maximum_salary_midpoint_lpa,

    s.fresher_jobs,

    s.fresher_salary_sample_size,

    s.average_fresher_salary_lpa,

    ROUND(
        100.0 * s.fresher_salary_sample_size
        / NULLIF(s.fresher_jobs, 0),
        2
    ) AS fresher_salary_coverage_percentage

FROM salary_summary s

CROSS JOIN median_summary m;


-- END OF MODULE 5

-- =====================================================
-- MODULE 6: LOCATION INTELLIGENCE ANALYTICS
-- =====================================================


-- QUERY 53: Location data coverage
-- Separates geographic labels from remote and unknown.

WITH location_classification AS (

    SELECT
        j.job_id,

        CASE
            WHEN l.city_name IS NULL
              OR TRIM(l.city_name) = ''
              OR l.city_name IN (
                  'Unknown', 'Not Available', 'N/A'
              )
                THEN 'Unknown Location'

            WHEN l.city_name = 'Remote'
                THEN 'Remote Location Label'

            WHEN l.city_name IN (
                'India', 'Pan India', 'Multiple Locations'
            )
                THEN 'Non-City Location'

            ELSE 'Potential Geographic Location'

        END AS location_type

    FROM job_postings j

    LEFT JOIN locations l
        ON j.location_id = l.location_id

)

SELECT
    location_type,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_share

FROM location_classification

GROUP BY location_type

ORDER BY total_jobs DESC;


-- QUERY 54: Top recruitment locations
-- Market share denominator: all job postings.

SELECT
    l.city_name,

    COUNT(j.job_id) AS total_jobs,

    COUNT(DISTINCT j.company_id)
        AS company_labels,

    COUNT(DISTINCT j.role_id)
        AS role_categories,

    ROUND(
        100.0 * COUNT(j.job_id)
        / NULLIF(
            (SELECT COUNT(*) FROM job_postings), 0
        ),
        2
    ) AS market_share_percentage

FROM locations l

JOIN job_postings j
    ON l.location_id = j.location_id

WHERE TRIM(l.city_name) <> ''
  AND l.city_name NOT IN (
      'Remote', 'Unknown', 'Not Available',
      'N/A', 'India', 'Pan India',
      'Multiple Locations'
  )

GROUP BY l.location_id, l.city_name

ORDER BY total_jobs DESC, l.city_name

LIMIT 20;


-- QUERY 55: Fresher-friendly recruitment locations
-- Minimum 30 postings for percentage-based ranking.

SELECT
    l.city_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    SUM(
        CASE WHEN j.is_early_career = 1
        THEN 1 ELSE 0 END
    ) AS early_career_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_percentage

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

WHERE TRIM(l.city_name) <> ''
  AND l.city_name NOT IN (
      'Remote', 'Unknown', 'Not Available',
      'N/A', 'India', 'Pan India',
      'Multiple Locations'
  )

GROUP BY l.location_id, l.city_name

HAVING COUNT(*) >= 30
   AND fresher_jobs > 0

ORDER BY
    fresher_percentage DESC,
    fresher_jobs DESC,
    l.city_name;


-- QUERY 56: Location and role demand matrix

SELECT
    l.city_name,

    r.role_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            SUM(COUNT(*)) OVER (
                PARTITION BY l.location_id
            ), 0
        ),
        2
    ) AS location_role_share_percentage

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

JOIN roles r
    ON j.role_id = r.role_id

WHERE TRIM(l.city_name) <> ''
  AND l.city_name NOT IN (
      'Remote', 'Unknown', 'Not Available',
      'N/A', 'India', 'Pan India',
      'Multiple Locations'
  )

GROUP BY
    l.location_id,
    l.city_name,
    r.role_id,
    r.role_name

ORDER BY
    l.city_name,
    total_jobs DESC,
    r.role_name;


-- QUERY 57: Top three roles per location

WITH location_role_counts AS (

    SELECT
        l.location_id,

        l.city_name,

        r.role_id,

        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE TRIM(l.city_name) <> ''
      AND l.city_name NOT IN (
          'Remote', 'Unknown', 'Not Available',
          'N/A', 'India', 'Pan India',
          'Multiple Locations'
      )

    GROUP BY
        l.location_id,
        l.city_name,
        r.role_id,
        r.role_name

),

ranked_roles AS (

    SELECT
        lrc.*,

        SUM(total_jobs) OVER (
            PARTITION BY location_id
        ) AS location_total_jobs,

        ROW_NUMBER() OVER (

            PARTITION BY location_id

            ORDER BY
                total_jobs DESC,
                role_name,
                role_id

        ) AS role_rank

    FROM location_role_counts lrc

)

SELECT
    city_name,

    location_total_jobs,

    role_rank,

    role_name,

    total_jobs,

    fresher_jobs,

    ROUND(
        100.0 * total_jobs
        / NULLIF(location_total_jobs, 0),
        2
    ) AS role_share_percentage

FROM ranked_roles

WHERE role_rank <= 3
  AND location_total_jobs >= 30

ORDER BY city_name, role_rank;


-- QUERY 58: Location-wise work mode distribution
-- Location and work mode are independent dimensions.

SELECT
    l.city_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.work_mode = 'On-site'
        THEN 1 ELSE 0 END
    ) AS onsite_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Remote'
        THEN 1 ELSE 0 END
    ) AS remote_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Hybrid'
        THEN 1 ELSE 0 END
    ) AS hybrid_jobs,

    SUM(
        CASE WHEN j.work_mode IS NULL
               OR j.work_mode NOT IN (
                   'On-site', 'Remote', 'Hybrid'
               )
        THEN 1 ELSE 0 END
    ) AS other_work_mode_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.work_mode IN (
                'Remote', 'Hybrid'
            )
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS flexible_work_percentage

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

WHERE TRIM(l.city_name) <> ''
  AND l.city_name NOT IN (
      'Remote', 'Unknown', 'Not Available',
      'N/A', 'India', 'Pan India',
      'Multiple Locations'
  )

GROUP BY l.location_id, l.city_name

HAVING COUNT(*) >= 30

ORDER BY total_jobs DESC, l.city_name;


-- QUERY 59: Location-wise salary benchmarking
-- Includes median, average and salary coverage.

WITH location_totals AS (

    SELECT
        l.location_id,

        l.city_name,

        COUNT(*) AS total_jobs

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    WHERE TRIM(l.city_name) <> ''
      AND l.city_name NOT IN (
          'Remote', 'Unknown', 'Not Available',
          'N/A', 'India', 'Pan India',
          'Multiple Locations'
      )

    GROUP BY l.location_id, l.city_name

),

ranked_salaries AS (

    SELECT
        j.location_id,

        j.salary_midpoint_lpa,

        ROW_NUMBER() OVER (

            PARTITION BY j.location_id

            ORDER BY
                j.salary_midpoint_lpa,
                j.job_id

        ) AS row_num,

        COUNT(*) OVER (
            PARTITION BY j.location_id
        ) AS sample_size

    FROM job_postings j

    JOIN location_totals lt
        ON j.location_id = lt.location_id

    WHERE j.salary_valid = 1
      AND j.salary_midpoint_lpa IS NOT NULL

),

salary_statistics AS (

    SELECT
        location_id,

        COUNT(*) AS salary_sample_size,

        ROUND(
            AVG(salary_midpoint_lpa), 2
        ) AS average_salary_lpa,

        ROUND(
            AVG(
                CASE
                    WHEN row_num IN (
                        FLOOR((sample_size + 1) / 2),
                        CEIL((sample_size + 1) / 2)
                    )
                    THEN salary_midpoint_lpa
                END
            ), 2
        ) AS median_salary_lpa,

        MIN(salary_midpoint_lpa)
            AS minimum_salary_midpoint_lpa,

        MAX(salary_midpoint_lpa)
            AS maximum_salary_midpoint_lpa

    FROM ranked_salaries

    GROUP BY location_id

)

SELECT
    lt.city_name,

    lt.total_jobs,

    ss.salary_sample_size,

    ROUND(
        100.0 * ss.salary_sample_size
        / NULLIF(lt.total_jobs, 0),
        2
    ) AS salary_coverage_percentage,

    ss.average_salary_lpa,

    ss.median_salary_lpa,

    ss.minimum_salary_midpoint_lpa,

    ss.maximum_salary_midpoint_lpa

FROM location_totals lt

JOIN salary_statistics ss
    ON lt.location_id = ss.location_id

WHERE ss.salary_sample_size >= 30

ORDER BY ss.median_salary_lpa DESC;


-- QUERY 60: Top five skills per recruitment location

WITH location_totals AS (
    SELECT
        l.location_id,
        l.city_name,
        COUNT(*) AS location_total_jobs
    FROM job_postings j
    JOIN locations l ON j.location_id = l.location_id
    WHERE TRIM(l.city_name) <> ''
      AND l.city_name NOT IN (
          'Remote', 'Unknown', 'Not Available',
          'N/A', 'India', 'Pan India',
          'Multiple Locations'
      )
    GROUP BY l.location_id, l.city_name
    HAVING COUNT(*) >= 30
),
location_skill_counts AS (
    SELECT
        j.location_id,
        js.skill_id,
        COUNT(*) AS jobs_requiring_skill
    FROM location_totals lt
    JOIN job_postings j ON lt.location_id = j.location_id
    JOIN job_skills js ON j.job_id = js.job_id
    GROUP BY j.location_id, js.skill_id
),
ranked_skills AS (
    SELECT
        lt.city_name,
        lt.location_total_jobs,
        s.skill_name,
        lsc.jobs_requiring_skill,
        ROW_NUMBER() OVER (
            PARTITION BY lsc.location_id
            ORDER BY lsc.jobs_requiring_skill DESC,
                     s.skill_name, lsc.skill_id
        ) AS skill_rank
    FROM location_skill_counts lsc
    JOIN location_totals lt ON lsc.location_id = lt.location_id
    JOIN skills s ON lsc.skill_id = s.skill_id
)
SELECT
    city_name,
    location_total_jobs,
    skill_rank,
    skill_name,
    jobs_requiring_skill,
    ROUND(
        100.0 * jobs_requiring_skill
        / NULLIF(location_total_jobs, 0), 2
    ) AS skill_demand_percentage
FROM ranked_skills
WHERE skill_rank <= 5
ORDER BY city_name, skill_rank;


-- QUERY 61: Geographic recruitment concentration
-- Cumulative share among included location labels.

WITH location_demand AS (

    SELECT
        l.location_id,

        l.city_name,

        COUNT(*) AS total_jobs

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    WHERE TRIM(l.city_name) <> ''
      AND l.city_name NOT IN (
          'Remote', 'Unknown', 'Not Available',
          'N/A', 'India', 'Pan India',
          'Multiple Locations'
      )

    GROUP BY l.location_id, l.city_name

)

SELECT
    ROW_NUMBER() OVER (
        ORDER BY total_jobs DESC, city_name, location_id
    ) AS location_rank,

    city_name,

    total_jobs,

    ROUND(
        100.0 * total_jobs
        / NULLIF(SUM(total_jobs) OVER (), 0),
        2
    ) AS geographic_market_share,

    ROUND(
        100.0 * SUM(total_jobs) OVER (

            ORDER BY
                total_jobs DESC,
                city_name,
                location_id

            ROWS BETWEEN
                UNBOUNDED PRECEDING
                AND CURRENT ROW

        ) / NULLIF(SUM(total_jobs) OVER (), 0),
        2
    ) AS cumulative_market_share

FROM location_demand

ORDER BY total_jobs DESC, city_name, location_id;


-- QUERY 62: Consolidated location dashboard KPIs

WITH location_summary AS (

    SELECT
        l.location_id,

        l.city_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    WHERE TRIM(l.city_name) <> ''
      AND l.city_name NOT IN (
          'Remote', 'Unknown', 'Not Available',
          'N/A', 'India', 'Pan India',
          'Multiple Locations'
      )

    GROUP BY l.location_id, l.city_name

),

market_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        COUNT(DISTINCT j.location_id)
            AS total_location_labels,

        SUM(
            CASE WHEN j.work_mode = 'Remote'
            THEN 1 ELSE 0 END
        ) AS remote_work_jobs,

        SUM(
            CASE WHEN l.city_name = 'Remote'
            THEN 1 ELSE 0 END
        ) AS remote_location_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS total_fresher_jobs

    FROM job_postings j

    LEFT JOIN locations l
        ON j.location_id = l.location_id

),

ranked_locations AS (

    SELECT
        ls.*,

        ROW_NUMBER() OVER (
            ORDER BY total_jobs DESC, city_name, location_id
        ) AS demand_rank,

        ROW_NUMBER() OVER (
            ORDER BY fresher_jobs DESC, city_name, location_id
        ) AS fresher_rank

    FROM location_summary ls

),

geographic_summary AS (

    SELECT
        COUNT(*) AS geographic_location_labels,

        COALESCE(SUM(total_jobs), 0)
            AS geographic_jobs,

        COALESCE(SUM(fresher_jobs), 0)
            AS geographic_fresher_jobs,

        MAX(
            CASE WHEN demand_rank = 1
            THEN city_name END
        ) AS leading_location,

        MAX(
            CASE WHEN demand_rank = 1
            THEN total_jobs END
        ) AS leading_location_jobs,

        MAX(
            CASE WHEN fresher_rank = 1
            THEN city_name END
        ) AS leading_fresher_location,

        MAX(
            CASE WHEN fresher_rank = 1
            THEN fresher_jobs END
        ) AS leading_fresher_location_jobs,

        SUM(
            CASE WHEN demand_rank <= 5
            THEN total_jobs ELSE 0 END
        ) AS top_five_location_jobs

    FROM ranked_locations

)

SELECT
    ms.total_jobs,

    ms.total_location_labels,

    gs.geographic_location_labels,

    gs.geographic_jobs,

    ROUND(
        100.0 * gs.geographic_jobs
        / NULLIF(ms.total_jobs, 0),
        2
    ) AS geographic_coverage_percentage,

    ms.remote_work_jobs,

    ms.remote_location_jobs,

    ms.total_fresher_jobs,

    gs.geographic_fresher_jobs,

    gs.leading_location,

    gs.leading_location_jobs,

    gs.leading_fresher_location,

    gs.leading_fresher_location_jobs,

    ROUND(
        100.0 * gs.top_five_location_jobs
        / NULLIF(gs.geographic_jobs, 0),
        2
    ) AS top_five_location_concentration

FROM market_summary ms

CROSS JOIN geographic_summary gs;


-- END OF MODULE 6

-- =====================================================
-- MODULE 7: COMPANY INTELLIGENCE ANALYTICS
-- =====================================================


-- QUERY 63: Company data coverage

SELECT
    COUNT(*) AS total_jobs,

    COUNT(DISTINCT j.company_id)
        AS active_company_labels,

    COUNT(j.company_rating)
        AS jobs_with_rating,

    SUM(
        CASE
            WHEN j.company_rating BETWEEN 1 AND 5
            THEN 1 ELSE 0
        END
    ) AS jobs_with_valid_rating,

    SUM(
        CASE
            WHEN j.company_rating IS NULL
              OR j.company_rating NOT BETWEEN 1 AND 5
            THEN 1 ELSE 0
        END
    ) AS jobs_without_valid_rating,

    COUNT(DISTINCT
        CASE
            WHEN j.company_rating BETWEEN 1 AND 5
            THEN j.company_id
        END
    ) AS company_labels_with_valid_rating,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN j.company_rating BETWEEN 1 AND 5
                THEN 1 ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS rating_coverage_percentage

FROM job_postings j;


-- QUERY 64: Top company labels by posting volume

SELECT
    c.company_name,

    COUNT(*) AS total_jobs,

    COUNT(DISTINCT j.role_id)
        AS role_categories,

    COUNT(DISTINCT j.location_id)
        AS location_labels,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            (SELECT COUNT(*) FROM job_postings), 0
        ),
        2
    ) AS market_share_percentage

FROM job_postings j

JOIN companies c
    ON j.company_id = c.company_id

GROUP BY c.company_id, c.company_name

ORDER BY total_jobs DESC, c.company_name

LIMIT 20;


-- QUERY 65: Fresher-friendly company labels
-- Minimum 20 total postings and 3 fresher postings.

SELECT
    c.company_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    SUM(
        CASE WHEN j.is_early_career = 1
        THEN 1 ELSE 0 END
    ) AS early_career_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_percentage,

    COUNT(DISTINCT
        CASE WHEN j.is_fresher_friendly = 1
        THEN j.role_id END
    ) AS fresher_role_categories

FROM job_postings j

JOIN companies c
    ON j.company_id = c.company_id

GROUP BY c.company_id, c.company_name

HAVING COUNT(*) >= 20
   AND fresher_jobs >= 3

ORDER BY
    fresher_percentage DESC,
    fresher_jobs DESC,
    c.company_name

LIMIT 25;


-- QUERY 66: Role demand among top 20 company labels

WITH top_companies AS (

    SELECT
        company_id,
        COUNT(*) AS company_total_jobs

    FROM job_postings

    GROUP BY company_id

    ORDER BY company_total_jobs DESC, company_id

    LIMIT 20

)

SELECT
    c.company_name,

    tc.company_total_jobs,

    r.role_name,

    COUNT(*) AS role_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(tc.company_total_jobs, 0),
        2
    ) AS role_share_percentage

FROM top_companies tc

JOIN companies c
    ON tc.company_id = c.company_id

JOIN job_postings j
    ON tc.company_id = j.company_id

JOIN roles r
    ON j.role_id = r.role_id

GROUP BY
    c.company_id,
    c.company_name,
    tc.company_total_jobs,
    r.role_id,
    r.role_name

ORDER BY
    tc.company_total_jobs DESC,
    c.company_name,
    role_jobs DESC,
    r.role_name;


-- QUERY 67: Company size bucket analysis
-- Uses source-provided posting-level size labels.

WITH size_data AS (

    SELECT
        company_id,

        COALESCE(
            NULLIF(TRIM(company_size_bucket), ''),
            'Unknown'
        ) AS size_bucket,

        is_fresher_friendly,

        is_early_career,

        salary_valid,

        salary_midpoint_lpa

    FROM job_postings

)

SELECT
    size_bucket,

    COUNT(*) AS total_jobs,

    COUNT(DISTINCT company_id)
        AS company_labels,

    SUM(
        CASE WHEN is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    SUM(
        CASE WHEN is_early_career = 1
        THEN 1 ELSE 0 END
    ) AS early_career_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_percentage,

    SUM(salary_valid = 1)
        AS salary_sample_size,

    ROUND(
        AVG(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ), 2
    ) AS average_salary_lpa

FROM size_data

GROUP BY size_bucket

ORDER BY total_jobs DESC;


-- QUERY 68: Company rating distribution
-- Ratings are posting-level source values.
-- Missing and invalid ratings remain separate.

WITH rating_data AS (

    SELECT
        company_id,

        is_fresher_friendly,

        CASE
            WHEN company_rating IS NULL
              OR company_rating NOT BETWEEN 1 AND 5
                THEN 'Unknown / Invalid'

            WHEN company_rating < 3
                THEN '1.0 to Below 3.0'

            WHEN company_rating < 4
                THEN '3.0 to Below 4.0'

            WHEN company_rating < 4.5
                THEN '4.0 to Below 4.5'

            ELSE '4.5 to 5.0'

        END AS rating_band

    FROM job_postings

)

SELECT
    rating_band,

    COUNT(*) AS total_jobs,

    COUNT(DISTINCT company_id)
        AS company_labels,

    SUM(
        CASE WHEN is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS posting_share_percentage

FROM rating_data

GROUP BY rating_band

ORDER BY total_jobs DESC;


-- QUERY 69: Company salary benchmarking
-- Minimum 10 valid salary observations.
-- Samples below 30 receive a warning.

SELECT
    c.company_name,

    COUNT(*) AS total_jobs,

    SUM(j.salary_valid = 1)
        AS salary_sample_size,

    ROUND(
        100.0 * SUM(j.salary_valid = 1)
        / NULLIF(COUNT(*), 0),
        2
    ) AS salary_coverage_percentage,

    ROUND(
        AVG(
            CASE WHEN j.salary_valid = 1
            THEN j.salary_midpoint_lpa END
        ), 2
    ) AS average_salary_lpa,

    MIN(
        CASE WHEN j.salary_valid = 1
        THEN j.salary_midpoint_lpa END
    ) AS minimum_salary_midpoint_lpa,

    MAX(
        CASE WHEN j.salary_valid = 1
        THEN j.salary_midpoint_lpa END
    ) AS maximum_salary_midpoint_lpa,

    CASE
        WHEN SUM(j.salary_valid = 1) < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'

    END AS sample_status

FROM job_postings j

JOIN companies c
    ON j.company_id = c.company_id

GROUP BY c.company_id, c.company_name

HAVING SUM(j.salary_valid = 1) >= 10

ORDER BY
    average_salary_lpa DESC,
    salary_sample_size DESC,
    c.company_name

LIMIT 25;


-- QUERY 70: Company-wise work mode distribution

SELECT
    c.company_name,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN j.work_mode = 'On-site'
        THEN 1 ELSE 0 END
    ) AS onsite_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Remote'
        THEN 1 ELSE 0 END
    ) AS remote_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Hybrid'
        THEN 1 ELSE 0 END
    ) AS hybrid_jobs,

    SUM(
        CASE WHEN j.work_mode IS NULL
               OR j.work_mode NOT IN (
                   'On-site', 'Remote', 'Hybrid'
               )
        THEN 1 ELSE 0 END
    ) AS other_work_mode_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.work_mode IN (
                'Remote', 'Hybrid'
            )
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS flexible_work_percentage

FROM job_postings j

JOIN companies c
    ON j.company_id = c.company_id

GROUP BY c.company_id, c.company_name

HAVING COUNT(*) >= 20

ORDER BY
    flexible_work_percentage DESC,
    total_jobs DESC,
    c.company_name

LIMIT 25;


-- QUERY 71: Top five skill labels
-- Among the top 20 company labels.

WITH top_companies AS (
    SELECT company_id, COUNT(*) AS company_total_jobs
    FROM job_postings
    GROUP BY company_id
    ORDER BY company_total_jobs DESC, company_id
    LIMIT 20
),
company_skill_counts AS (
    SELECT
        j.company_id,
        js.skill_id,
        COUNT(*) AS jobs_requiring_skill
    FROM top_companies tc
    JOIN job_postings j ON tc.company_id = j.company_id
    JOIN job_skills js ON j.job_id = js.job_id
    GROUP BY j.company_id, js.skill_id
),
ranked_skills AS (
    SELECT
        csc.company_id,
        tc.company_total_jobs,
        s.skill_name,
        csc.jobs_requiring_skill,
        ROW_NUMBER() OVER (
            PARTITION BY csc.company_id
            ORDER BY csc.jobs_requiring_skill DESC,
                     s.skill_name, csc.skill_id
        ) AS skill_rank
    FROM company_skill_counts csc
    JOIN top_companies tc ON csc.company_id = tc.company_id
    JOIN skills s ON csc.skill_id = s.skill_id
)
SELECT
    c.company_name,
    rs.company_total_jobs,
    rs.skill_rank,
    rs.skill_name,
    rs.jobs_requiring_skill,
    ROUND(
        100.0 * rs.jobs_requiring_skill
        / NULLIF(rs.company_total_jobs, 0), 2
    ) AS skill_demand_percentage
FROM ranked_skills rs
JOIN companies c ON rs.company_id = c.company_id
WHERE rs.skill_rank <= 5
ORDER BY
    rs.company_total_jobs DESC,
    c.company_name,
    rs.skill_rank;


-- QUERY 72: Company posting concentration
-- Denominator includes all company labels.

WITH company_counts AS (

    SELECT
        c.company_id,

        c.company_name,

        COUNT(*) AS total_jobs

    FROM job_postings j

    JOIN companies c
        ON j.company_id = c.company_id

    GROUP BY c.company_id, c.company_name

),

ranked_companies AS (

    SELECT
        cc.*,

        ROW_NUMBER() OVER (
            ORDER BY total_jobs DESC,
                     company_name,
                     company_id
        ) AS company_rank,

        SUM(total_jobs) OVER ()
            AS market_total_jobs,

        SUM(total_jobs) OVER (

            ORDER BY total_jobs DESC,
                     company_name,
                     company_id

            ROWS BETWEEN
                UNBOUNDED PRECEDING
                AND CURRENT ROW

        ) AS cumulative_jobs

    FROM company_counts cc

)

SELECT
    company_rank,

    company_name,

    total_jobs,

    ROUND(
        100.0 * total_jobs
        / NULLIF(market_total_jobs, 0),
        2
    ) AS market_share_percentage,

    ROUND(
        100.0 * cumulative_jobs
        / NULLIF(market_total_jobs, 0),
        2
    ) AS cumulative_market_share

FROM ranked_companies

WHERE company_rank <= 25

ORDER BY company_rank;


-- QUERY 73: Consolidated company dashboard KPIs

WITH company_summary AS (

    SELECT
        c.company_id,

        c.company_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(j.salary_valid = 1)
            AS valid_salary_jobs

    FROM job_postings j

    JOIN companies c
        ON j.company_id = c.company_id

    GROUP BY c.company_id, c.company_name

),

ranked_companies AS (

    SELECT
        cs.*,

        ROW_NUMBER() OVER (
            ORDER BY total_jobs DESC,
                     company_name,
                     company_id
        ) AS demand_rank,

        ROW_NUMBER() OVER (
            ORDER BY fresher_jobs DESC,
                     company_name,
                     company_id
        ) AS fresher_rank

    FROM company_summary cs

)

SELECT
    COUNT(*) AS active_company_labels,

    SUM(total_jobs) AS total_jobs,

    SUM(fresher_jobs) AS total_fresher_jobs,

    SUM(
        CASE WHEN fresher_jobs > 0
        THEN 1 ELSE 0 END
    ) AS fresher_friendly_company_labels,

    ROUND(
        100.0 * SUM(
            CASE WHEN fresher_jobs > 0
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS fresher_friendly_company_percentage,

    SUM(
        CASE WHEN total_jobs = 1
        THEN 1 ELSE 0 END
    ) AS single_posting_company_labels,

    SUM(
        CASE WHEN total_jobs >= 20
        THEN 1 ELSE 0 END
    ) AS high_volume_company_labels,

    SUM(
        CASE WHEN valid_salary_jobs > 0
        THEN 1 ELSE 0 END
    ) AS company_labels_with_salary_data,

    ROUND(
        AVG(total_jobs), 2
    ) AS average_jobs_per_company_label,

    MAX(
        CASE WHEN demand_rank = 1
        THEN company_name END
    ) AS leading_company_label,

    MAX(
        CASE WHEN demand_rank = 1
        THEN total_jobs END
    ) AS leading_company_jobs,

    MAX(
        CASE WHEN fresher_rank = 1
        THEN company_name END
    ) AS leading_fresher_company_label,

    MAX(
        CASE WHEN fresher_rank = 1
        THEN fresher_jobs END
    ) AS leading_fresher_company_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN demand_rank <= 10
            THEN total_jobs ELSE 0 END
        ) / NULLIF(SUM(total_jobs), 0),
        2
    ) AS top_ten_company_concentration

FROM ranked_companies;


-- END OF MODULE 7

-- =====================================================
-- MODULE 8: EXPERIENCE BARRIER ANALYSIS
-- =====================================================


-- QUERY 74: Minimum experience requirement distribution

SELECT
    experience_min_yrs AS minimum_experience_years,

    COUNT(*) AS total_jobs,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS known_experience_share_percentage,

    SUM(salary_valid = 1)
        AS valid_salary_jobs,

    ROUND(
        AVG(
            CASE WHEN salary_valid = 1
            THEN salary_midpoint_lpa END
        ), 2
    ) AS average_salary_lpa

FROM job_postings

WHERE experience_known = 1

GROUP BY experience_min_yrs

ORDER BY experience_min_yrs;


-- QUERY 75: Role-wise experience requirements

SELECT
    r.role_name,

    COUNT(*) AS total_jobs,

    SUM(j.experience_known = 1)
        AS known_experience_jobs,

    SUM(j.experience_known = 0)
        AS unknown_experience_jobs,

    ROUND(
        AVG(
            CASE WHEN j.experience_known = 1
            THEN j.experience_min_yrs END
        ), 2
    ) AS average_minimum_experience,

    ROUND(
        AVG(
            CASE WHEN j.experience_known = 1
            THEN j.experience_max_yrs END
        ), 2
    ) AS average_maximum_experience,

    MIN(
        CASE WHEN j.experience_known = 1
        THEN j.experience_min_yrs END
    ) AS lowest_experience_requirement,

    MAX(
        CASE WHEN j.experience_known = 1
        THEN j.experience_min_yrs END
    ) AS highest_minimum_experience

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

GROUP BY r.role_id, r.role_name

ORDER BY average_minimum_experience DESC;


-- QUERY 76: Cumulative experience accessibility
-- Measures postings meeting the minimum experience
-- threshold, not complete candidate eligibility.

WITH role_accessibility AS (

    SELECT
        r.role_id,

        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(j.experience_known = 1)
            AS known_experience_jobs,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs <= 0
            THEN 1 ELSE 0 END
        ) AS accessible_at_zero_years,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs <= 1
            THEN 1 ELSE 0 END
        ) AS accessible_at_one_year,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs <= 2
            THEN 1 ELSE 0 END
        ) AS accessible_at_two_years,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs <= 3
            THEN 1 ELSE 0 END
        ) AS accessible_at_three_years

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    role_name,

    total_jobs,

    known_experience_jobs,

    accessible_at_zero_years,

    accessible_at_one_year,

    accessible_at_two_years,

    accessible_at_three_years,

    ROUND(
        100.0 * accessible_at_zero_years
        / NULLIF(total_jobs, 0), 2
    ) AS zero_year_accessibility_percentage,

    ROUND(
        100.0 * accessible_at_one_year
        / NULLIF(total_jobs, 0), 2
    ) AS one_year_accessibility_percentage,

    ROUND(
        100.0 * accessible_at_two_years
        / NULLIF(total_jobs, 0), 2
    ) AS two_year_accessibility_percentage,

    ROUND(
        100.0 * accessible_at_three_years
        / NULLIF(total_jobs, 0), 2
    ) AS three_year_accessibility_percentage

FROM role_accessibility

ORDER BY zero_year_accessibility_percentage DESC;


-- QUERY 77: Location-wise experience barriers
-- Minimum 100 known-experience postings.

SELECT
    l.city_name,

    COUNT(*) AS total_jobs,

    SUM(j.experience_known = 1)
        AS known_experience_jobs,

    SUM(j.experience_known = 0)
        AS unknown_experience_jobs,

    SUM(
        CASE WHEN j.experience_known = 1
              AND j.experience_min_yrs > 0
        THEN 1 ELSE 0 END
    ) AS experience_required_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        100.0 * SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs > 0
            THEN 1 ELSE 0 END
        ) / NULLIF(
            SUM(j.experience_known = 1), 0
        ), 2
    ) AS experience_barrier_percentage,

    ROUND(
        AVG(
            CASE WHEN j.experience_known = 1
            THEN j.experience_min_yrs END
        ), 2
    ) AS average_minimum_experience

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

WHERE LOWER(TRIM(l.city_name)) NOT IN (
    'remote',
    'unknown',
    'not available',
    'united states'
)

GROUP BY l.location_id, l.city_name

HAVING SUM(j.experience_known = 1) >= 100

ORDER BY experience_barrier_percentage DESC;


-- QUERY 78: Potential entry-level title mismatch
-- Title matching is a heuristic, not proof of
-- misleading recruitment practices.

WITH entry_level_titles AS (

    SELECT
        j.job_id,

        j.job_title,

        r.role_name,

        c.company_name,

        j.experience_raw,

        j.experience_min_yrs,

        j.experience_max_yrs,

        j.experience_known,

        CASE

            WHEN j.experience_known = 0
                THEN 'Unknown Experience'

            WHEN j.experience_min_yrs = 0
                THEN 'Zero Experience Accepted'

            WHEN j.experience_min_yrs <= 2
                THEN 'Prior Experience Required'

            ELSE 'Higher Experience Required'

        END AS title_experience_status

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    JOIN companies c
        ON j.company_id = c.company_id

    WHERE REGEXP_LIKE(

        j.job_title,

        '(^|[^[:alnum:]])(fresher[s]?|entry[ -]level|graduate trainee|trainee|junior|jr[.]?)([^[:alnum:]]|$)',

        'i'

    )

)

SELECT
    role_name,

    title_experience_status,

    COUNT(*) AS total_jobs,

    ROUND(
        AVG(
            CASE WHEN experience_known = 1
            THEN experience_min_yrs END
        ), 2
    ) AS average_minimum_experience

FROM entry_level_titles

GROUP BY role_name, title_experience_status

ORDER BY role_name, total_jobs DESC;


-- QUERY 79: Experience range flexibility
-- Range width is not evidence of employer flexibility.

WITH experience_ranges AS (

    SELECT
        job_id,

        is_fresher_friendly,

        experience_max_yrs - experience_min_yrs
            AS experience_range_width,

        CASE

            WHEN experience_max_yrs
                 - experience_min_yrs = 0
                THEN 'Fixed Requirement'

            WHEN experience_max_yrs
                 - experience_min_yrs <= 2
                THEN 'Narrow Range: Up to 2 Years'

            WHEN experience_max_yrs
                 - experience_min_yrs <= 5
                THEN 'Moderate Range: 2 to 5 Years'

            ELSE 'Broad Range: Above 5 Years'

        END AS range_category

    FROM job_postings

    WHERE experience_known = 1

)

SELECT
    range_category,

    COUNT(*) AS total_jobs,

    SUM(
        CASE WHEN is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    ROUND(
        AVG(experience_range_width), 2
    ) AS average_range_width,

    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS posting_share_percentage

FROM experience_ranges

GROUP BY range_category

ORDER BY total_jobs DESC;


-- QUERY 80: Top ten skills by experience segment

WITH segmented_jobs AS (

    SELECT
        job_id,

        CASE

            WHEN experience_min_yrs = 0
                THEN 'Fresher'

            WHEN experience_min_yrs <= 2
                THEN 'Junior'

            WHEN experience_min_yrs <= 5
                THEN 'Mid-Level'

            WHEN experience_min_yrs <= 8
                THEN 'Senior'

            ELSE 'Experienced 9+'

        END AS experience_segment

    FROM job_postings

    WHERE experience_known = 1

),

segment_totals AS (

    SELECT
        experience_segment,

        COUNT(*) AS segment_total_jobs

    FROM segmented_jobs

    GROUP BY experience_segment

),

skill_counts AS (

    SELECT
        sj.experience_segment,

        s.skill_id,

        s.skill_name,

        COUNT(DISTINCT sj.job_id)
            AS jobs_requiring_skill

    FROM segmented_jobs sj

    JOIN job_skills js
        ON sj.job_id = js.job_id

    JOIN skills s
        ON js.skill_id = s.skill_id

    GROUP BY
        sj.experience_segment,
        s.skill_id,
        s.skill_name

),

ranked_skills AS (

    SELECT
        sc.*,

        ROW_NUMBER() OVER (

            PARTITION BY experience_segment

            ORDER BY
                jobs_requiring_skill DESC,
                skill_name,
                skill_id

        ) AS skill_rank

    FROM skill_counts sc

)

SELECT
    rs.experience_segment,

    st.segment_total_jobs,

    rs.skill_rank,

    rs.skill_name,

    rs.jobs_requiring_skill,

    ROUND(
        100.0 * rs.jobs_requiring_skill
        / NULLIF(st.segment_total_jobs, 0),
        2
    ) AS skill_demand_percentage

FROM ranked_skills rs

JOIN segment_totals st
    ON rs.experience_segment = st.experience_segment

WHERE rs.skill_rank <= 10

ORDER BY

    FIELD(
        rs.experience_segment,
        'Fresher',
        'Junior',
        'Mid-Level',
        'Senior',
        'Experienced 9+'
    ),

    rs.skill_rank;


-- QUERY 81: Fresher versus experienced salary comparison
-- Experienced segment requires more than two years.
-- This is descriptive, not a causal salary premium.

WITH role_salary AS (

    SELECT
        r.role_id,

        r.role_name,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
                  AND j.salary_valid = 1
            THEN 1 ELSE 0 END
        ) AS fresher_salary_sample,

        AVG(
            CASE WHEN j.is_fresher_friendly = 1
                  AND j.salary_valid = 1
            THEN j.salary_midpoint_lpa END
        ) AS fresher_average_salary,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs > 2
            THEN 1 ELSE 0 END
        ) AS experienced_total_jobs,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs > 2
                  AND j.salary_valid = 1
            THEN 1 ELSE 0 END
        ) AS experienced_salary_sample,

        AVG(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs > 2
                  AND j.salary_valid = 1
            THEN j.salary_midpoint_lpa END
        ) AS experienced_average_salary

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    role_name,

    fresher_total_jobs,

    fresher_salary_sample,

    ROUND(fresher_average_salary, 2)
        AS fresher_average_salary_lpa,

    experienced_total_jobs,

    experienced_salary_sample,

    ROUND(experienced_average_salary, 2)
        AS experienced_average_salary_lpa,

    ROUND(
        experienced_average_salary
        - fresher_average_salary, 2
    ) AS salary_difference_lpa,

    ROUND(
        experienced_average_salary
        / NULLIF(fresher_average_salary, 0),
        2
    ) AS salary_ratio,

    CASE

        WHEN fresher_salary_sample = 0
          OR experienced_salary_sample = 0
            THEN 'Insufficient Data'

        WHEN fresher_salary_sample < 30
          OR experienced_salary_sample < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'

    END AS sample_status

FROM role_salary

ORDER BY fresher_total_jobs DESC;


-- QUERY 82: Additional opportunities at one year
-- Compares minimum experience thresholds.

WITH role_opportunities AS (

    SELECT
        r.role_id,

        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs = 0
            THEN 1 ELSE 0 END
        ) AS zero_year_jobs,

        SUM(
            CASE WHEN j.experience_known = 1
                  AND j.experience_min_yrs <= 1
            THEN 1 ELSE 0 END
        ) AS one_year_jobs

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

),

accessibility_metrics AS (

    SELECT
        role_name,

        total_jobs,

        zero_year_jobs,

        one_year_jobs,

        one_year_jobs - zero_year_jobs
            AS additional_jobs_at_one_year,

        ROUND(
            100.0 * zero_year_jobs
            / NULLIF(total_jobs, 0),
            2
        ) AS zero_year_accessibility,

        ROUND(
            100.0 * one_year_jobs
            / NULLIF(total_jobs, 0),
            2
        ) AS one_year_accessibility

    FROM role_opportunities

)

SELECT
    am.*,

    ROUND(
        one_year_accessibility
        - zero_year_accessibility,
        2
    ) AS accessibility_gain_pp,

    DENSE_RANK() OVER (
        ORDER BY zero_year_accessibility DESC
    ) AS fresher_accessibility_rank,

    DENSE_RANK() OVER (
        ORDER BY additional_jobs_at_one_year DESC
    ) AS additional_opportunity_rank

FROM accessibility_metrics am

ORDER BY fresher_accessibility_rank, role_name;


-- QUERY 83: Consolidated experience barrier KPIs

WITH experience_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(experience_known = 1)
            AS known_experience_jobs,

        SUM(experience_known = 0)
            AS unknown_experience_jobs,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs = 0
            THEN 1 ELSE 0 END
        ) AS zero_year_jobs,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs > 0
            THEN 1 ELSE 0 END
        ) AS experience_required_jobs,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs <= 1
            THEN 1 ELSE 0 END
        ) AS accessible_at_one_year,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs <= 2
            THEN 1 ELSE 0 END
        ) AS accessible_at_two_years,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs > 2
            THEN 1 ELSE 0 END
        ) AS experienced_jobs,

        AVG(
            CASE WHEN experience_known = 1
            THEN experience_min_yrs END
        ) AS average_minimum_experience

    FROM job_postings

)

SELECT
    total_jobs,

    known_experience_jobs,

    unknown_experience_jobs,

    zero_year_jobs,

    experience_required_jobs,

    accessible_at_one_year,

    accessible_at_two_years,

    experienced_jobs,

    ROUND(
        100.0 * experience_required_jobs
        / NULLIF(known_experience_jobs, 0),
        2
    ) AS experience_barrier_percentage,

    ROUND(
        100.0 * zero_year_jobs
        / NULLIF(total_jobs, 0),
        2
    ) AS fresher_accessibility_percentage,

    ROUND(
        100.0 * accessible_at_two_years
        / NULLIF(total_jobs, 0),
        2
    ) AS early_career_accessibility_percentage,

    accessible_at_one_year - zero_year_jobs
        AS additional_jobs_at_one_year,

    accessible_at_two_years - zero_year_jobs
        AS additional_jobs_at_two_years,

    ROUND(average_minimum_experience, 2)
        AS average_minimum_experience_years

FROM experience_summary;


-- END OF MODULE 8

-- =====================================================
-- MODULE 9: SKILL COMBINATION ANALYSIS
-- =====================================================


-- QUERY 84: Most demanded skill pairs overall

WITH pair_counts AS (
    SELECT
        a.skill_id AS skill_one_id,
        b.skill_id AS skill_two_id,
        COUNT(*) AS jobs_with_both_skills
    FROM job_skills a
    JOIN job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id
    GROUP BY a.skill_id, b.skill_id
)
SELECT
    s1.skill_name AS skill_one,
    s2.skill_name AS skill_two,
    p.jobs_with_both_skills,
    ROUND(
        100.0 * p.jobs_with_both_skills /
        NULLIF((SELECT COUNT(*) FROM job_postings), 0), 2
    ) AS support_percentage
FROM pair_counts p
JOIN skills s1 ON p.skill_one_id = s1.skill_id
JOIN skills s2 ON p.skill_two_id = s2.skill_id
ORDER BY
    jobs_with_both_skills DESC,
    skill_one,
    skill_two
LIMIT 25;


-- QUERY 85: Top Data Analyst skill combinations

SELECT
    s1.skill_name AS skill_one,

    s2.skill_name AS skill_two,

    COUNT(*) AS jobs_with_both_skills,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM job_postings j2
                JOIN roles r2
                    ON j2.role_id = r2.role_id
                WHERE r2.role_name = 'Data Analyst'
            ), 0
        ), 2
    ) AS role_support_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN job_skills a
    ON j.job_id = a.job_id

JOIN job_skills b
    ON a.job_id = b.job_id
    AND a.skill_id < b.skill_id

JOIN skills s1
    ON a.skill_id = s1.skill_id

JOIN skills s2
    ON b.skill_id = s2.skill_id

WHERE r.role_name = 'Data Analyst'

GROUP BY
    s1.skill_id,
    s1.skill_name,
    s2.skill_id,
    s2.skill_name

ORDER BY
    jobs_with_both_skills DESC,
    skill_one,
    skill_two

LIMIT 25;


-- QUERY 86: Top fresher skill combinations

SELECT
    s1.skill_name AS skill_one,

    s2.skill_name AS skill_two,

    COUNT(*) AS fresher_jobs,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM job_postings
                WHERE is_fresher_friendly = 1
            ), 0
        ), 2
    ) AS fresher_support_percentage

FROM job_postings j

JOIN job_skills a
    ON j.job_id = a.job_id

JOIN job_skills b
    ON a.job_id = b.job_id
    AND a.skill_id < b.skill_id

JOIN skills s1
    ON a.skill_id = s1.skill_id

JOIN skills s2
    ON b.skill_id = s2.skill_id

WHERE j.is_fresher_friendly = 1

GROUP BY
    s1.skill_id,
    s1.skill_name,
    s2.skill_id,
    s2.skill_name

ORDER BY
    fresher_jobs DESC,
    skill_one,
    skill_two

LIMIT 25;


-- QUERY 87: Fresher Data Analyst skill pairs

SELECT
    s1.skill_name AS skill_one,

    s2.skill_name AS skill_two,

    COUNT(*) AS fresher_analyst_jobs,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM job_postings j2
                JOIN roles r2
                    ON j2.role_id = r2.role_id
                WHERE r2.role_name = 'Data Analyst'
                AND j2.is_fresher_friendly = 1
            ), 0
        ), 2
    ) AS support_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN job_skills a
    ON j.job_id = a.job_id

JOIN job_skills b
    ON a.job_id = b.job_id
    AND a.skill_id < b.skill_id

JOIN skills s1
    ON a.skill_id = s1.skill_id

JOIN skills s2
    ON b.skill_id = s2.skill_id

WHERE r.role_name = 'Data Analyst'
AND j.is_fresher_friendly = 1

GROUP BY
    s1.skill_id,
    s1.skill_name,
    s2.skill_id,
    s2.skill_name

ORDER BY
    fresher_analyst_jobs DESC,
    skill_one,
    skill_two

LIMIT 20;


-- QUERY 88: Top ten skill pairs for every role

WITH role_totals AS (

    SELECT
        role_id,
        COUNT(*) AS total_jobs

    FROM job_postings

    GROUP BY role_id

),

pair_counts AS (

    SELECT
        j.role_id,

        a.skill_id AS skill_one_id,

        b.skill_id AS skill_two_id,

        COUNT(*) AS pair_jobs

    FROM job_postings j

    JOIN job_skills a
        ON j.job_id = a.job_id

    JOIN job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id

    GROUP BY
        j.role_id,
        a.skill_id,
        b.skill_id

),

ranked_pairs AS (

    SELECT
        pc.*,

        ROW_NUMBER() OVER (

            PARTITION BY role_id

            ORDER BY
                pair_jobs DESC,
                skill_one_id,
                skill_two_id

        ) AS pair_rank

    FROM pair_counts pc

)

SELECT
    r.role_name,

    rp.pair_rank,

    s1.skill_name AS skill_one,

    s2.skill_name AS skill_two,

    rp.pair_jobs,

    ROUND(
        100.0 * rp.pair_jobs /
        NULLIF(rt.total_jobs, 0), 2
    ) AS support_percentage

FROM ranked_pairs rp

JOIN roles r
    ON rp.role_id = r.role_id

JOIN role_totals rt
    ON rp.role_id = rt.role_id

JOIN skills s1
    ON rp.skill_one_id = s1.skill_id

JOIN skills s2
    ON rp.skill_two_id = s2.skill_id

WHERE rp.pair_rank <= 10

ORDER BY
    r.role_name,
    rp.pair_rank;


-- QUERY 89: Core Data Analyst skill bundles
-- Exact normalized skill labels.

WITH analyst_skills AS (

    SELECT
        j.job_id,

        j.is_fresher_friendly,

        j.is_early_career,

        MAX(
            CASE WHEN s.skill_name = 'SQL'
            THEN 1 ELSE 0 END
        ) AS has_sql,

        MAX(
            CASE WHEN s.skill_name = 'Python'
            THEN 1 ELSE 0 END
        ) AS has_python,

        MAX(
            CASE WHEN s.skill_name = 'Excel'
            THEN 1 ELSE 0 END
        ) AS has_excel,

        MAX(
            CASE WHEN s.skill_name = 'Power BI'
            THEN 1 ELSE 0 END
        ) AS has_power_bi

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    LEFT JOIN job_skills js
        ON j.job_id = js.job_id

    LEFT JOIN skills s
        ON js.skill_id = s.skill_id

    WHERE r.role_name = 'Data Analyst'

    GROUP BY
        j.job_id,
        j.is_fresher_friendly,
        j.is_early_career

),

bundle_matches AS (

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Python' AS skill_bundle,
        has_sql * has_python AS matched
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Excel',
        has_sql * has_excel
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Power BI',
        has_sql * has_power_bi
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'Excel + Power BI',
        has_excel * has_power_bi
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'Python + Power BI',
        has_python * has_power_bi
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'Python + Excel',
        has_python * has_excel
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Excel + Power BI',
        has_sql * has_excel * has_power_bi
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Python + Power BI',
        has_sql * has_python * has_power_bi
    FROM analyst_skills

    UNION ALL

    SELECT
        job_id,
        is_fresher_friendly,
        is_early_career,
        'SQL + Python + Excel + Power BI',
        has_sql * has_python *
        has_excel * has_power_bi
    FROM analyst_skills

)

SELECT
    skill_bundle,

    SUM(matched) AS total_matching_jobs,

    SUM(
        CASE WHEN is_fresher_friendly = 1
        THEN matched ELSE 0 END
    ) AS fresher_matching_jobs,

    SUM(
        CASE WHEN is_early_career = 1
        THEN matched ELSE 0 END
    ) AS early_career_matching_jobs,

    ROUND(
        100.0 * SUM(matched) /
        NULLIF(COUNT(*), 0), 2
    ) AS analyst_support_percentage,

    ROUND(
        100.0 * SUM(
            CASE WHEN is_fresher_friendly = 1
            THEN matched ELSE 0 END
        ) /
        NULLIF(
            SUM(is_fresher_friendly = 1), 0
        ), 2
    ) AS fresher_support_percentage

FROM bundle_matches

GROUP BY skill_bundle

ORDER BY
    total_matching_jobs DESC,
    skill_bundle;


-- QUERY 90: Skill association strength
-- Population: postings with recorded skills.
-- Minimum 30 pair observations.

WITH eligible_jobs AS (
    SELECT job_id
    FROM job_postings
    WHERE skills_known = 1
),
population AS (
    SELECT COUNT(*) AS total_jobs
    FROM eligible_jobs
),
skill_counts AS (
    SELECT js.skill_id, COUNT(*) AS skill_jobs
    FROM job_skills js
    JOIN eligible_jobs e ON js.job_id = e.job_id
    GROUP BY js.skill_id
    HAVING COUNT(*) >= 30
),
frequent_job_skills AS (
    -- A pair cannot appear more often than either of its skills.
    -- DISTINCT is redundant under the bridge PK, but prevents CTE merging.
    SELECT DISTINCT js.job_id, js.skill_id
    FROM job_skills js
    JOIN eligible_jobs e ON js.job_id = e.job_id
    JOIN skill_counts sc ON js.skill_id = sc.skill_id
),
pair_counts AS (
    SELECT
        a.skill_id AS skill_one_id,
        b.skill_id AS skill_two_id,
        COUNT(*) AS pair_jobs
    FROM frequent_job_skills a
    JOIN frequent_job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id
    GROUP BY a.skill_id, b.skill_id
    HAVING COUNT(*) >= 30
)
SELECT
    s1.skill_name AS skill_one,
    s2.skill_name AS skill_two,
    p.pair_jobs,
    c1.skill_jobs AS skill_one_jobs,
    c2.skill_jobs AS skill_two_jobs,
    ROUND(
        100.0 * p.pair_jobs /
        NULLIF(n.total_jobs, 0), 2
    ) AS support_percentage,
    ROUND(
        100.0 * p.pair_jobs /
        NULLIF(c1.skill_jobs, 0), 2
    ) AS confidence_one_to_two,
    ROUND(
        100.0 * p.pair_jobs /
        NULLIF(c2.skill_jobs, 0), 2
    ) AS confidence_two_to_one,
    ROUND(
        1.0 * p.pair_jobs * n.total_jobs /
        NULLIF(1.0 * c1.skill_jobs * c2.skill_jobs, 0), 4
    ) AS lift
FROM pair_counts p
JOIN skill_counts c1 ON p.skill_one_id = c1.skill_id
JOIN skill_counts c2 ON p.skill_two_id = c2.skill_id
JOIN skills s1 ON p.skill_one_id = s1.skill_id
JOIN skills s2 ON p.skill_two_id = s2.skill_id
CROSS JOIN population n
ORDER BY
    lift DESC,
    pair_jobs DESC,
    skill_one,
    skill_two
LIMIT 30;


-- QUERY 91: Salary association by skill pair
-- Minimum 30 valid salary observations.

WITH pair_salary AS (
    -- First find only pairs that meet the original salary sample threshold.
    SELECT
        a.skill_id AS skill_one_id,
        b.skill_id AS skill_two_id,
        SUM(j.salary_valid = 1) AS salary_sample_size,
        AVG(j.salary_midpoint_lpa) AS average_salary,
        MIN(j.salary_midpoint_lpa) AS minimum_salary,
        MAX(j.salary_midpoint_lpa) AS maximum_salary
    FROM job_postings j
    JOIN job_skills a ON j.job_id = a.job_id
    JOIN job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id
    WHERE j.salary_valid = 1
    GROUP BY a.skill_id, b.skill_id
    HAVING SUM(j.salary_valid = 1) >= 30
),
qualified_pairs AS (
    -- Preserve the all-postings denominator for each qualifying pair.
    SELECT
        p.*,
        (
            SELECT COUNT(*)
            FROM job_skills a
            JOIN job_skills b
                ON b.job_id = a.job_id
                AND b.skill_id = p.skill_two_id
            WHERE a.skill_id = p.skill_one_id
        ) AS total_pair_jobs
    FROM pair_salary p
)
SELECT
    s1.skill_name AS skill_one,
    s2.skill_name AS skill_two,
    p.total_pair_jobs,
    p.salary_sample_size,
    ROUND(
        100.0 * p.salary_sample_size /
        NULLIF(p.total_pair_jobs, 0), 2
    ) AS salary_coverage_percentage,
    ROUND(p.average_salary, 2) AS average_salary_lpa,
    ROUND(p.minimum_salary, 2) AS minimum_salary_lpa,
    ROUND(p.maximum_salary, 2) AS maximum_salary_lpa
FROM qualified_pairs p
JOIN skills s1 ON p.skill_one_id = s1.skill_id
JOIN skills s2 ON p.skill_two_id = s2.skill_id
ORDER BY
    average_salary_lpa DESC,
    salary_sample_size DESC,
    skill_one,
    skill_two
LIMIT 25;


-- QUERY 92: Top three-skill combinations
-- Restricted to Data Analyst postings.

WITH role_jobs AS (
    SELECT j.job_id, j.is_fresher_friendly
    FROM job_postings j
    JOIN roles r ON j.role_id = r.role_id
    WHERE r.role_name = 'Data Analyst'
),
frequent_skills AS (
    SELECT js.skill_id
    FROM role_jobs j
    JOIN job_skills js ON j.job_id = js.job_id
    GROUP BY js.skill_id
    HAVING COUNT(*) >= 5
),
frequent_job_skills AS (
    -- A qualifying triple cannot contain a skill with fewer than five jobs.
    SELECT DISTINCT js.job_id, js.skill_id
    FROM role_jobs j
    JOIN job_skills js ON j.job_id = js.job_id
    JOIN frequent_skills fs ON js.skill_id = fs.skill_id
),
triple_counts AS (
    SELECT
        a.skill_id AS skill_one_id,
        b.skill_id AS skill_two_id,
        c.skill_id AS skill_three_id,
        COUNT(*) AS matching_jobs,
        SUM(
            CASE WHEN j.is_fresher_friendly = 1
                THEN 1 ELSE 0 END
        ) AS fresher_jobs
    FROM frequent_job_skills a
    JOIN frequent_job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id
    JOIN frequent_job_skills c
        ON b.job_id = c.job_id
        AND b.skill_id < c.skill_id
    JOIN role_jobs j ON a.job_id = j.job_id
    GROUP BY a.skill_id, b.skill_id, c.skill_id
    HAVING COUNT(*) >= 5
)
SELECT
    s1.skill_name AS skill_one,
    s2.skill_name AS skill_two,
    s3.skill_name AS skill_three,
    t.matching_jobs,
    t.fresher_jobs,
    ROUND(
        100.0 * t.matching_jobs /
        NULLIF((SELECT COUNT(*) FROM role_jobs), 0), 2
    ) AS support_percentage
FROM triple_counts t
JOIN skills s1 ON t.skill_one_id = s1.skill_id
JOIN skills s2 ON t.skill_two_id = s2.skill_id
JOIN skills s3 ON t.skill_three_id = s3.skill_id
ORDER BY
    matching_jobs DESC,
    skill_one,
    skill_two,
    skill_three
LIMIT 20;


-- QUERY 93: Consolidated skill combination KPIs

WITH bridge_skill_counts AS (
    SELECT job_id, COUNT(skill_id) AS listed_skills
    FROM job_skills
    GROUP BY job_id
),
posting_skill_counts AS (
    SELECT
        j.job_id,
        j.is_fresher_friendly,
        COALESCE(bsc.listed_skills, 0) AS listed_skills
    FROM job_postings j
    LEFT JOIN bridge_skill_counts bsc ON j.job_id = bsc.job_id
),
posting_summary AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(listed_skills > 0)
            AS jobs_with_skills,

        SUM(listed_skills >= 2)
            AS jobs_with_skill_pairs,

        SUM(listed_skills >= 3)
            AS jobs_with_skill_triples,

        SUM(
            CASE WHEN is_fresher_friendly = 1
                 AND listed_skills >= 2
            THEN 1 ELSE 0 END
        ) AS fresher_jobs_with_pairs,

        SUM(
            listed_skills *
            (listed_skills - 1) / 2
        ) AS total_pair_occurrences,

        SUM(
            listed_skills *
            (listed_skills - 1) *
            (listed_skills - 2) / 6
        ) AS total_triple_occurrences

    FROM posting_skill_counts

),

pair_counts AS (

    SELECT
        a.skill_id AS skill_one_id,

        b.skill_id AS skill_two_id,

        COUNT(*) AS pair_jobs

    FROM job_skills a

    JOIN job_skills b
        ON a.job_id = b.job_id
        AND a.skill_id < b.skill_id

    GROUP BY
        a.skill_id,
        b.skill_id

),

pair_summary AS (

    SELECT
        COUNT(*) AS unique_skill_pairs,

        SUM(pair_jobs >= 30)
            AS pairs_with_30_or_more_jobs,

        COALESCE(SUM(pair_jobs), 0)
            AS counted_pair_occurrences

    FROM pair_counts

),

top_pair AS (

    SELECT
        s1.skill_name AS skill_one,

        s2.skill_name AS skill_two,

        p.pair_jobs

    FROM pair_counts p

    JOIN skills s1
        ON p.skill_one_id = s1.skill_id

    JOIN skills s2
        ON p.skill_two_id = s2.skill_id

    WHERE p.pair_jobs = (SELECT MAX(pair_jobs) FROM pair_counts)

    ORDER BY
        p.pair_jobs DESC,
        s1.skill_name,
        s2.skill_name

    LIMIT 1

)

SELECT
    ps.total_jobs,

    ps.jobs_with_skills,

    ps.jobs_with_skill_pairs,

    ps.jobs_with_skill_triples,

    ps.fresher_jobs_with_pairs,

    p.unique_skill_pairs,

    p.pairs_with_30_or_more_jobs,

    CAST(ps.total_pair_occurrences AS UNSIGNED)
        AS total_pair_occurrences,

    CAST(ps.total_triple_occurrences AS UNSIGNED)
        AS total_triple_occurrences,

    CASE

        WHEN ps.total_pair_occurrences =
             p.counted_pair_occurrences
            THEN 'PASS'

        ELSE 'FAIL'

    END AS pair_count_validation,

    ROUND(
        100.0 * ps.jobs_with_skill_pairs /
        NULLIF(ps.total_jobs, 0), 2
    ) AS skill_pair_coverage_percentage,

    CONCAT(t.skill_one, ' + ', t.skill_two)
        AS most_common_skill_pair,

    t.pair_jobs AS most_common_pair_jobs

FROM posting_summary ps

CROSS JOIN pair_summary p

LEFT JOIN top_pair t
    ON 1 = 1;


-- END OF MODULE 9

-- =====================================================
-- MODULE 10: SMART BUSINESS INSIGHTS
-- =====================================================


-- QUERY 94: Role opportunity score
-- Exploratory weighted score:
-- Fresher volume: 40%
-- Fresher accessibility: 35%
-- Early-career accessibility: 25%

WITH role_metrics AS (

    SELECT
        r.role_id,
        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(
            CASE WHEN j.is_early_career = 1
            THEN 1 ELSE 0 END
        ) AS early_career_jobs,

        100.0 * SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / COUNT(*) AS fresher_percentage,

        100.0 * SUM(
            CASE WHEN j.is_early_career = 1
            THEN 1 ELSE 0 END
        ) / COUNT(*) AS early_career_percentage

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

),

scored_roles AS (

    SELECT
        rm.*,

        ROUND(

            40.0 * fresher_jobs /
            NULLIF(MAX(fresher_jobs) OVER (), 0)

            +

            35.0 * fresher_percentage /
            NULLIF(MAX(fresher_percentage) OVER (), 0)

            +

            25.0 * early_career_percentage /
            NULLIF(
                MAX(early_career_percentage) OVER (),
                0
            ),

            2

        ) AS opportunity_score

    FROM role_metrics rm

)

SELECT
    role_name,
    total_jobs,
    fresher_jobs,
    early_career_jobs,

    ROUND(fresher_percentage, 2)
        AS fresher_percentage,

    ROUND(early_career_percentage, 2)
        AS early_career_percentage,

    opportunity_score,

    DENSE_RANK() OVER (
        ORDER BY opportunity_score DESC
    ) AS opportunity_rank

FROM scored_roles

ORDER BY opportunity_rank, role_name;


-- QUERY 95: Fresher location opportunity score
-- Only major city labels are included.
-- Minimum 100 total postings.
-- Volume weight: 60%
-- Fresher accessibility weight: 40%

WITH city_metrics AS (

    SELECT
        l.location_id,
        l.city_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(
            CASE WHEN j.is_early_career = 1
            THEN 1 ELSE 0 END
        ) AS early_career_jobs,

        100.0 * SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / COUNT(*) AS fresher_percentage

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    WHERE l.city_name IN (

        'Mumbai',
        'Bengaluru',
        'Pune',
        'Hyderabad',
        'Chennai',
        'Noida',
        'Gurugram',
        'Delhi',
        'Kolkata',
        'Ahmedabad'

    )

    GROUP BY l.location_id, l.city_name

    HAVING COUNT(*) >= 100

),

scored_cities AS (

    SELECT
        cm.*,

        ROUND(

            60.0 * fresher_jobs /
            NULLIF(MAX(fresher_jobs) OVER (), 0)

            +

            40.0 * fresher_percentage /
            NULLIF(
                MAX(fresher_percentage) OVER (),
                0
            ),

            2

        ) AS opportunity_score

    FROM city_metrics cm

)

SELECT
    city_name,
    total_jobs,
    fresher_jobs,
    early_career_jobs,

    ROUND(fresher_percentage, 2)
        AS fresher_percentage,

    opportunity_score,

    DENSE_RANK() OVER (
        ORDER BY opportunity_score DESC
    ) AS opportunity_rank

FROM scored_cities

ORDER BY opportunity_rank, city_name;


-- QUERY 96: Fresher skill priority ranking
-- Demand-based ranking, not a measure of
-- learning difficulty or guaranteed employability.

WITH role_totals AS (

    SELECT
        role_id,
        COUNT(*) AS fresher_role_jobs

    FROM job_postings

    WHERE is_fresher_friendly = 1

    GROUP BY role_id

),

skill_demand AS (

    SELECT
        j.role_id,
        js.skill_id,

        COUNT(*) AS matching_jobs

    FROM job_postings j

    JOIN job_skills js
        ON j.job_id = js.job_id

    WHERE j.is_fresher_friendly = 1

    GROUP BY j.role_id, js.skill_id

),

ranked_skills AS (

    SELECT
        sd.*,

        ROW_NUMBER() OVER (

            PARTITION BY role_id

            ORDER BY
                matching_jobs DESC,
                skill_id

        ) AS priority_rank

    FROM skill_demand sd

)

SELECT
    r.role_name,
    rs.priority_rank,
    s.skill_name,
    rs.matching_jobs,
    rt.fresher_role_jobs,

    ROUND(
        100.0 * rs.matching_jobs /
        NULLIF(rt.fresher_role_jobs, 0),
        2
    ) AS fresher_demand_percentage,

    CASE

        WHEN rs.priority_rank <= 3
            THEN 'Top Demand'

        WHEN rs.priority_rank <= 7
            THEN 'High Demand'

        ELSE 'Additional Demand'

    END AS demand_category

FROM ranked_skills rs

JOIN roles r
    ON rs.role_id = r.role_id

JOIN skills s
    ON rs.skill_id = s.skill_id

JOIN role_totals rt
    ON rs.role_id = rt.role_id

WHERE rs.priority_rank <= 10

ORDER BY r.role_name, rs.priority_rank;


-- QUERY 97: Fresher company opportunity ranking
-- Minimum 20 total postings and 3 fresher postings.
-- Score uses volume and accessibility equally.

WITH company_metrics AS (

    SELECT
        c.company_id,
        c.company_name,

        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        100.0 * SUM(
            CASE WHEN j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) / COUNT(*) AS fresher_percentage

    FROM job_postings j

    JOIN companies c
        ON j.company_id = c.company_id

    WHERE LOWER(TRIM(c.company_name)) NOT IN (

        'leading client',
        'confidential',
        'top mnc',
        'not disclosed',
        'unknown',
        'us mnc (analytics)',
        'client of kaizen'

    )

    GROUP BY c.company_id, c.company_name

    HAVING COUNT(*) >= 20

    AND SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) >= 3

),

scored_companies AS (

    SELECT
        cm.*,

        ROUND(

            50.0 * fresher_jobs /
            NULLIF(MAX(fresher_jobs) OVER (), 0)

            +

            50.0 * fresher_percentage /
            NULLIF(
                MAX(fresher_percentage) OVER (),
                0
            ),

            2

        ) AS opportunity_score

    FROM company_metrics cm

)

SELECT
    company_name,
    total_jobs,
    fresher_jobs,

    ROUND(fresher_percentage, 2)
        AS fresher_percentage,

    opportunity_score,

    DENSE_RANK() OVER (
        ORDER BY opportunity_score DESC
    ) AS opportunity_rank

FROM scored_companies

ORDER BY opportunity_rank, company_name

LIMIT 25;


-- QUERY 98: Salary transparency alerts
-- Coverage thresholds are exploratory rules.

WITH salary_metrics AS (

    SELECT
        r.role_name,

        COUNT(*) AS total_jobs,

        SUM(j.salary_valid = 1)
            AS valid_salary_jobs,

        SUM(j.salary_status = 'Undisclosed')
            AS undisclosed_salary_jobs,

        ROUND(
            100.0 * SUM(j.salary_valid = 1)
            / COUNT(*), 2
        ) AS valid_salary_coverage

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    GROUP BY r.role_id, r.role_name

)

SELECT
    sm.*,

    CASE

        WHEN valid_salary_coverage < 10
            THEN 'Very Low Coverage'

        WHEN valid_salary_coverage < 25
            THEN 'Low Coverage'

        WHEN valid_salary_coverage < 50
            THEN 'Moderate Coverage'

        ELSE 'Higher Coverage'

    END AS coverage_alert,

    CASE

        WHEN valid_salary_jobs < 30
            THEN 'Limited Sample'

        ELSE 'Larger Sample'

    END AS sample_status

FROM salary_metrics sm

ORDER BY valid_salary_coverage;


-- QUERY 99: Remote fresher opportunity analysis

SELECT
    r.role_name,

    COUNT(*) AS total_role_jobs,

    SUM(
        CASE WHEN j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS fresher_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Remote'
        THEN 1 ELSE 0 END
    ) AS remote_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Remote'
              AND j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS remote_fresher_jobs,

    SUM(
        CASE WHEN j.work_mode = 'Hybrid'
              AND j.is_fresher_friendly = 1
        THEN 1 ELSE 0 END
    ) AS hybrid_fresher_jobs,

    ROUND(

        100.0 * SUM(
            CASE WHEN j.work_mode = 'Remote'
                  AND j.is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        )

        /

        NULLIF(
            SUM(
                CASE WHEN j.is_fresher_friendly = 1
                THEN 1 ELSE 0 END
            ), 0
        ),

        2

    ) AS fresher_remote_percentage

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

GROUP BY r.role_id, r.role_name

ORDER BY
    remote_fresher_jobs DESC,
    r.role_name;


-- QUERY 100: Personalized skill matching
-- Example profile:
-- Data Analyst, zero years of experience.
-- SQL, Python, Excel and Power BI.
-- Matches recorded skill labels only.

WITH candidate_skills AS (

    SELECT 'SQL' AS skill_name

    UNION ALL SELECT 'Python'

    UNION ALL SELECT 'Excel'

    UNION ALL SELECT 'Power BI'

),

job_matches AS (

    SELECT
        j.job_id,

        COUNT(s.skill_id)
            AS listed_skill_count,

        SUM(
            CASE WHEN cs.skill_name IS NOT NULL
            THEN 1 ELSE 0 END
        ) AS matched_skill_count,

        GROUP_CONCAT(

            CASE WHEN cs.skill_name IS NOT NULL
            THEN s.skill_name END

            ORDER BY s.skill_name
            SEPARATOR ', '

        ) AS matched_skills,

        GROUP_CONCAT(

            CASE WHEN cs.skill_name IS NULL
            THEN s.skill_name END

            ORDER BY s.skill_name
            SEPARATOR ', '

        ) AS other_listed_skills

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    JOIN job_skills js
        ON j.job_id = js.job_id

    JOIN skills s
        ON js.skill_id = s.skill_id

    LEFT JOIN candidate_skills cs
        ON s.skill_name = cs.skill_name

    WHERE r.role_name = 'Data Analyst'

    AND j.is_fresher_friendly = 1

    GROUP BY
        j.job_id

    HAVING SUM(
        CASE WHEN cs.skill_name IS NOT NULL
        THEN 1 ELSE 0 END
    ) > 0

)

SELECT
    jm.job_id,
    j.job_title,
    c.company_name,
    l.city_name,
    j.work_mode,
    jm.listed_skill_count,
    jm.matched_skill_count,
    jm.matched_skills,
    jm.other_listed_skills,

    ROUND(
        100.0 * jm.matched_skill_count /
        NULLIF(jm.listed_skill_count, 0),
        2
    ) AS listed_skill_overlap_percentage,

    ROUND(
        100.0 * jm.matched_skill_count /
        NULLIF(
            (SELECT COUNT(*) FROM candidate_skills),
            0
        ),
        2
    ) AS candidate_skill_usage_percentage,

    CASE WHEN j.salary_valid = 1
        THEN j.salary_midpoint_lpa
        ELSE NULL
    END AS salary_midpoint_lpa,

    j.job_url

FROM job_matches jm

JOIN job_postings j
    ON jm.job_id = j.job_id

JOIN companies c
    ON j.company_id = c.company_id

LEFT JOIN locations l
    ON j.location_id = l.location_id

ORDER BY
    listed_skill_overlap_percentage DESC,
    jm.matched_skill_count DESC,
    jm.job_id

LIMIT 25;


-- QUERY 101: Entry-level title mismatch alerts
-- Heuristic title matching.

SELECT
    j.job_id,
    j.job_title,
    r.role_name,
    c.company_name,
    l.city_name,
    j.experience_raw,
    j.experience_min_yrs,
    j.experience_max_yrs,

    CASE

        WHEN j.experience_min_yrs > 2
            THEN 'Higher Experience Required'

        ELSE 'Prior Experience Required'

    END AS experience_alert

FROM job_postings j

JOIN roles r
    ON j.role_id = r.role_id

JOIN companies c
    ON j.company_id = c.company_id

LEFT JOIN locations l
    ON j.location_id = l.location_id

WHERE j.experience_known = 1

AND j.experience_min_yrs > 0

AND REGEXP_LIKE(

    j.job_title,

    '(^|[^[:alnum:]])(fresher[s]?|entry[ -]level|graduate trainee|trainee|junior|jr[.]?)([^[:alnum:]]|$)',

    'i'

)

ORDER BY
    j.experience_min_yrs DESC,
    j.job_id

LIMIT 30;


-- QUERY 102: Automated business insight cards
-- Structured output for future FastAPI endpoint.

WITH overall_metrics AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(
            CASE WHEN is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS fresher_jobs,

        SUM(
            CASE WHEN is_early_career = 1
            THEN 1 ELSE 0 END
        ) AS early_career_jobs,

        SUM(experience_known = 1)
            AS known_experience_jobs,

        SUM(
            CASE WHEN experience_known = 1
                  AND experience_min_yrs > 0
            THEN 1 ELSE 0 END
        ) AS experience_required_jobs,

        SUM(salary_valid = 1)
            AS valid_salary_jobs,

        SUM(
            CASE WHEN work_mode = 'Remote'
                  AND is_fresher_friendly = 1
            THEN 1 ELSE 0 END
        ) AS remote_fresher_jobs

    FROM job_postings

),

top_fresher_role AS (

    SELECT
        r.role_name,

        COUNT(*) AS fresher_jobs

    FROM job_postings j

    JOIN roles r
        ON j.role_id = r.role_id

    WHERE j.is_fresher_friendly = 1

    GROUP BY r.role_id, r.role_name

    ORDER BY fresher_jobs DESC, r.role_name

    LIMIT 1

),

top_fresher_city AS (

    SELECT
        l.city_name,

        COUNT(*) AS fresher_jobs

    FROM job_postings j

    JOIN locations l
        ON j.location_id = l.location_id

    WHERE j.is_fresher_friendly = 1

    AND l.city_name IN (

        'Mumbai', 'Bengaluru', 'Pune',
        'Hyderabad', 'Chennai', 'Noida',
        'Gurugram', 'Delhi', 'Kolkata',
        'Ahmedabad'

    )

    GROUP BY l.location_id, l.city_name

    ORDER BY fresher_jobs DESC, l.city_name

    LIMIT 1

),

top_fresher_skill AS (

    SELECT
        s.skill_name,

        COUNT(*) AS fresher_jobs

    FROM job_postings j

    JOIN job_skills js
        ON j.job_id = js.job_id

    JOIN skills s
        ON js.skill_id = s.skill_id

    WHERE j.is_fresher_friendly = 1

    GROUP BY s.skill_id, s.skill_name

    ORDER BY fresher_jobs DESC, s.skill_name

    LIMIT 1

),

insights AS (

    SELECT
        1 AS insight_id,

        'Experience' AS category,

        'Experience Barrier' AS title,

        CONCAT(
            ROUND(
                100.0 * experience_required_jobs /
                NULLIF(known_experience_jobs, 0),
                2
            ),
            '% of postings with known experience ',
            'require prior experience.'
        ) AS description,

        'warning' AS insight_type

    FROM overall_metrics

    UNION ALL

    SELECT
        2,
        'Roles',
        'Leading Fresher Role',

        CONCAT(
            role_name,
            ' has ',
            fresher_jobs,
            ' zero-experience postings.'
        ),

        'opportunity'

    FROM top_fresher_role

    UNION ALL

    SELECT
        3,
        'Location',
        'Leading Fresher City',

        CONCAT(
            city_name,
            ' has ',
            fresher_jobs,
            ' fresher postings among selected cities.'
        ),

        'opportunity'

    FROM top_fresher_city

    UNION ALL

    SELECT
        4,
        'Skills',
        'Most Listed Fresher Skill',

        CONCAT(
            skill_name,
            ' appears in ',
            fresher_jobs,
            ' fresher postings.'
        ),

        'information'

    FROM top_fresher_skill

    UNION ALL

    SELECT
        5,
        'Salary',
        'Salary Data Coverage',

        CONCAT(
            'Only ',
            ROUND(
                100.0 * valid_salary_jobs /
                NULLIF(total_jobs, 0), 2
            ),
            '% of postings have valid annual ',
            'salary ranges.'
        ),

        'warning'

    FROM overall_metrics

    UNION ALL

    SELECT
        6,
        'Experience',
        'Early Career Opportunity',

        CONCAT(
            early_career_jobs - fresher_jobs,
            ' additional postings meet a ',
            'two-year minimum experience threshold.'
        ),

        'opportunity'

    FROM overall_metrics

    UNION ALL

    SELECT
        7,
        'Work Mode',
        'Remote Fresher Opportunities',

        CONCAT(
            remote_fresher_jobs,
            ' fresher postings are classified as remote.'
        ),

        'information'

    FROM overall_metrics

)

SELECT
    insight_id,
    category,
    title,
    description,
    insight_type

FROM insights

ORDER BY insight_id;


-- QUERY 103: Dataset reliability indicators
-- No fabricated overall data quality score.

WITH quality_metrics AS (

    SELECT
        COUNT(*) AS total_jobs,

        SUM(experience_known = 1)
            AS known_experience_jobs,

        SUM(salary_valid = 1)
            AS valid_salary_jobs,

        SUM(
            CASE WHEN skills_known = 1
            THEN 1 ELSE 0 END
        ) AS known_skill_jobs,

        SUM(
            CASE WHEN location_id IS NOT NULL
            THEN 1 ELSE 0 END
        ) AS recorded_location_jobs,

        SUM(
            CASE WHEN job_url IS NOT NULL
                  AND TRIM(job_url) <> ''
            THEN 1 ELSE 0 END
        ) AS recorded_url_jobs,

        SUM(
            CASE WHEN job_description IS NOT NULL
                  AND TRIM(job_description) <> ''
            THEN 1 ELSE 0 END
        ) AS recorded_description_jobs

    FROM job_postings

),

coverage_metrics AS (

    SELECT
        'Experience' AS metric,
        known_experience_jobs AS available_records,
        total_jobs
    FROM quality_metrics

    UNION ALL

    SELECT
        'Valid Salary',
        valid_salary_jobs,
        total_jobs
    FROM quality_metrics

    UNION ALL

    SELECT
        'Recorded Skills',
        known_skill_jobs,
        total_jobs
    FROM quality_metrics

    UNION ALL

    SELECT
        'Recorded Location Label',
        recorded_location_jobs,
        total_jobs
    FROM quality_metrics

    UNION ALL

    SELECT
        'Recorded Job URL',
        recorded_url_jobs,
        total_jobs
    FROM quality_metrics

    UNION ALL

    SELECT
        'Recorded Description',
        recorded_description_jobs,
        total_jobs
    FROM quality_metrics

)

SELECT
    metric,
    total_jobs,
    available_records,

    total_jobs - available_records
        AS unavailable_records,

    ROUND(
        100.0 * available_records /
        NULLIF(total_jobs, 0),
        2
    ) AS coverage_percentage,

    CASE

        WHEN available_records /
             NULLIF(total_jobs, 0) >= 0.95
            THEN 'High Coverage'

        WHEN available_records /
             NULLIF(total_jobs, 0) >= 0.75
            THEN 'Moderate Coverage'

        WHEN available_records /
             NULLIF(total_jobs, 0) >= 0.50
            THEN 'Limited Coverage'

        ELSE 'Low Coverage'

    END AS coverage_status

FROM coverage_metrics

ORDER BY coverage_percentage DESC;


-- END OF MODULE 10
