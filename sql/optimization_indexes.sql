
-- =====================================================
-- FRESHERHIRE INTELLIGENCE
-- MODULE 11: SQL PERFORMANCE ENGINEERING
-- COMPOSITE INDEX EVALUATION
-- =====================================================

USE fresherhire_db;


-- =====================================================
-- 01. CREATE INVISIBLE CANDIDATE INDEXES
-- Requires administrative INDEX privileges.
-- Execute this section only once.
-- =====================================================

CREATE INDEX idx_job_role_fresher
ON job_postings (
    role_id,
    is_fresher_friendly
)
INVISIBLE;


CREATE INDEX idx_job_location_role_fresher
ON job_postings (
    location_id,
    role_id,
    is_fresher_friendly
)
INVISIBLE;


CREATE INDEX idx_job_fresher_mode
ON job_postings (
    is_fresher_friendly,
    work_mode
)
INVISIBLE;


-- =====================================================
-- 02. VERIFY CANDIDATE INDEXES
-- =====================================================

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

AND INDEX_NAME IN (
    'idx_job_role_fresher',
    'idx_job_location_role_fresher',
    'idx_job_fresher_mode'
)

ORDER BY
    INDEX_NAME,
    SEQ_IN_INDEX;


-- =====================================================
-- 03. VERIFY DATABASE RECORD COUNT
-- =====================================================

SELECT
    COUNT(*) AS total_jobs,
    SUM(is_fresher_friendly = 1) AS fresher_jobs,
    SUM(is_early_career = 1) AS early_career_jobs,
    SUM(salary_valid = 1) AS valid_salary_jobs

FROM job_postings;


-- =====================================================
-- END OF CANDIDATE INDEX CREATION
-- =====================================================
