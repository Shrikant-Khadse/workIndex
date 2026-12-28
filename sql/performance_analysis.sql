
-- =====================================================
-- FRESHERHIRE INTELLIGENCE
-- MODULE 11: SQL PERFORMANCE ENGINEERING
-- BASELINE EXECUTION PLAN ANALYSIS
-- =====================================================

USE fresherhire_db;


-- TEST 01: Exact database record counts

SELECT 'job_postings' AS table_name,
       COUNT(*) AS total_records
FROM job_postings

UNION ALL

SELECT 'job_skills', COUNT(*)
FROM job_skills

UNION ALL

SELECT 'companies', COUNT(*)
FROM companies

UNION ALL

SELECT 'skills', COUNT(*)
FROM skills;


-- TEST 02: Dashboard KPI execution plan

EXPLAIN ANALYZE

SELECT
    COUNT(*) AS total_jobs,
    SUM(is_fresher_friendly = 1) AS fresher_jobs,
    SUM(is_early_career = 1) AS early_career_jobs,
    SUM(salary_valid = 1) AS valid_salary_jobs

FROM job_postings;


-- TEST 03: Role and fresher filtering

EXPLAIN

SELECT
    job_id,
    job_title,
    company_id,
    location_id,
    work_mode

FROM job_postings

WHERE role_id = 2
AND is_fresher_friendly = 1

ORDER BY job_id

LIMIT 25;


-- TEST 04: Detailed role filtering execution plan

EXPLAIN FORMAT=JSON

SELECT
    job_id,
    job_title,
    company_id,
    location_id,
    work_mode

FROM job_postings

WHERE role_id = 2
AND is_fresher_friendly = 1

ORDER BY job_id

LIMIT 25;


-- TEST 05: Actual role filtering performance

EXPLAIN ANALYZE

SELECT
    job_id,
    job_title,
    company_id,
    location_id,
    work_mode

FROM job_postings

WHERE role_id = 2
AND is_fresher_friendly = 1

ORDER BY job_id

LIMIT 25;


-- TEST 06: Role-wise skill aggregation

EXPLAIN ANALYZE

SELECT
    j.role_id,
    js.skill_id,
    COUNT(*) AS matching_jobs

FROM job_postings j

JOIN job_skills js
    ON j.job_id = js.job_id

GROUP BY
    j.role_id,
    js.skill_id;


-- TEST 07: Overall skill pair aggregation

EXPLAIN ANALYZE

SELECT
    a.skill_id AS skill_one,
    b.skill_id AS skill_two,
    COUNT(*) AS matching_jobs

FROM job_skills a

JOIN job_skills b
    ON a.job_id = b.job_id
    AND a.skill_id < b.skill_id

GROUP BY
    a.skill_id,
    b.skill_id

ORDER BY matching_jobs DESC,
         skill_one,
         skill_two

LIMIT 20;


-- TEST 08: Role-specific skill pair aggregation

EXPLAIN ANALYZE

SELECT
    a.skill_id AS skill_one,
    b.skill_id AS skill_two,
    COUNT(*) AS matching_jobs

FROM job_postings j

JOIN job_skills a
    ON j.job_id = a.job_id

JOIN job_skills b
    ON a.job_id = b.job_id
    AND a.skill_id < b.skill_id

WHERE j.role_id = 2

GROUP BY
    a.skill_id,
    b.skill_id

ORDER BY matching_jobs DESC,
         skill_one,
         skill_two

LIMIT 20;


-- TEST 09: Salary filtering and aggregation

EXPLAIN ANALYZE

SELECT
    role_id,
    COUNT(*) AS salary_sample_size,
    AVG(salary_midpoint_lpa) AS average_salary

FROM job_postings

WHERE salary_valid = 1

GROUP BY role_id;


-- TEST 10: Location and role filtering

EXPLAIN ANALYZE

SELECT
    j.job_id,
    j.job_title,
    j.company_id,
    j.work_mode

FROM job_postings j

JOIN locations l
    ON j.location_id = l.location_id

WHERE l.city_name = 'Mumbai'
AND j.role_id = 2
AND j.is_fresher_friendly = 1

ORDER BY j.job_id

LIMIT 25;


-- TEST 11: Remote fresher opportunity filtering

EXPLAIN ANALYZE

SELECT
    job_id,
    job_title,
    company_id,
    location_id

FROM job_postings

WHERE is_fresher_friendly = 1
AND work_mode = 'Remote'

ORDER BY job_id

LIMIT 25;


-- TEST 12: Personalized skill matching aggregation

EXPLAIN ANALYZE

SELECT
    j.job_id,
    COUNT(*) AS matched_skill_count

FROM job_postings j

JOIN job_skills js
    ON j.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

WHERE j.role_id = 2
AND j.is_fresher_friendly = 1

AND s.skill_name IN (
    'SQL',
    'Python',
    'Excel',
    'Power BI'
)

GROUP BY j.job_id

ORDER BY matched_skill_count DESC,
         j.job_id

LIMIT 25;


-- =====================================================
-- END OF BASELINE EXECUTION PLAN ANALYSIS
-- =====================================================
