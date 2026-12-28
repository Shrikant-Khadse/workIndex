
-- =====================================================
-- FRESHERHIRE INTELLIGENCE
-- Module 11: Finalize Composite Indexes
-- =====================================================
--
-- Benchmark results:
--
-- IDX01: 86.06% latency reduction, 7.18x speedup
-- IDX02: 69.75% latency reduction, 3.31x speedup
-- IDX03: 74.03% latency reduction, 3.85x speedup
--
-- Result equivalence: 3/3 PASS
-- Total measured executions: 60
--
-- =====================================================

USE fresherhire_db;


-- 1. Activate validated composite indexes

ALTER TABLE job_postings
ALTER INDEX idx_job_role_fresher VISIBLE;

ALTER TABLE job_postings
ALTER INDEX idx_job_location_role_fresher VISIBLE;

ALTER TABLE job_postings
ALTER INDEX idx_job_fresher_mode VISIBLE;


-- 2. Verify index visibility

SELECT
    TABLE_NAME,
    INDEX_NAME,
    SEQ_IN_INDEX,
    COLUMN_NAME,
    CARDINALITY,
    IS_VISIBLE,
    INDEX_TYPE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'fresherhire_db'
AND TABLE_NAME = 'job_postings'
AND INDEX_NAME IN (
    'idx_job_role_fresher',
    'idx_job_location_role_fresher',
    'idx_job_fresher_mode'
)
ORDER BY
    INDEX_NAME,
    SEQ_IN_INDEX;


-- 3. Verify total database indexes

SELECT
    COUNT(DISTINCT TABLE_NAME, INDEX_NAME)
        AS total_database_indexes
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'fresherhire_db';


-- 4. Verify business KPI counts

SELECT
    COUNT(*) AS total_jobs,
    SUM(is_fresher_friendly = 1) AS fresher_jobs,
    SUM(is_early_career = 1) AS early_career_jobs,
    SUM(salary_valid = 1) AS valid_salary_jobs
FROM job_postings;


-- 5. Verify job-skill relationships

SELECT
    COUNT(*) AS total_job_skill_relationships
FROM job_skills;


-- =====================================================
-- END OF INDEX FINALIZATION
-- =====================================================
