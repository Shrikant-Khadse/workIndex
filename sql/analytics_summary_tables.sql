-- =============================================================
-- PROJECT: FRESHERHIRE INTELLIGENCE
-- MODULE: ANALYTICAL SUMMARY TABLES
-- DATABASE: MySQL 8.0
-- PURPOSE: Precomputed skill combination analytics
-- =============================================================

USE fresherhire_db;


-- =============================================================
-- TABLE 1: OVERALL SKILL PAIR SUMMARY
-- =============================================================

CREATE TABLE analytics_skill_pair_summary (

    skill_one_id INT NOT NULL,

    skill_two_id INT NOT NULL,

    pair_jobs BIGINT UNSIGNED NOT NULL,

    eligible_pair_jobs BIGINT UNSIGNED NOT NULL,

    salary_sample_size BIGINT UNSIGNED NOT NULL,

    average_salary_lpa DECIMAL(20,6) NULL,

    minimum_salary_lpa DECIMAL(10,2) NULL,

    maximum_salary_lpa DECIMAL(10,2) NULL,

    PRIMARY KEY (
        skill_one_id,
        skill_two_id
    ),

    INDEX idx_asp_pair_demand (
        pair_jobs DESC,
        skill_one_id,
        skill_two_id
    ),

    INDEX idx_asp_eligible_demand (
        eligible_pair_jobs DESC
    ),

    INDEX idx_asp_salary_sample (
        salary_sample_size DESC
    ),

    CONSTRAINT chk_asp_skill_order
        CHECK (skill_one_id < skill_two_id),

    CONSTRAINT chk_asp_pair_count
        CHECK (pair_jobs > 0),

    CONSTRAINT chk_asp_eligible_count
        CHECK (eligible_pair_jobs <= pair_jobs),

    CONSTRAINT chk_asp_salary_count
        CHECK (salary_sample_size <= pair_jobs)

) ENGINE = InnoDB;


-- =============================================================
-- TABLE 2: ROLE-WISE SKILL PAIR SUMMARY
-- =============================================================

CREATE TABLE analytics_role_skill_pair_summary (

    role_id INT NOT NULL,

    skill_one_id INT NOT NULL,

    skill_two_id INT NOT NULL,

    pair_jobs BIGINT UNSIGNED NOT NULL,

    PRIMARY KEY (
        role_id,
        skill_one_id,
        skill_two_id
    ),

    INDEX idx_arsp_role_demand (
        role_id,
        pair_jobs DESC,
        skill_one_id,
        skill_two_id
    ),

    CONSTRAINT chk_arsp_skill_order
        CHECK (skill_one_id < skill_two_id),

    CONSTRAINT chk_arsp_pair_count
        CHECK (pair_jobs > 0)

) ENGINE = InnoDB;


-- =============================================================
-- VERIFY SUMMARY TABLE CREATION
-- =============================================================

SELECT
    TABLE_NAME,
    ENGINE,
    TABLE_COLLATION

FROM information_schema.TABLES

WHERE TABLE_SCHEMA = DATABASE()

AND TABLE_NAME IN (
    'analytics_skill_pair_summary',
    'analytics_role_skill_pair_summary'
)

ORDER BY TABLE_NAME;


-- =============================================================
-- VERIFY INITIAL RECORD COUNTS
-- =============================================================

SELECT
    'analytics_skill_pair_summary' AS table_name,
    COUNT(*) AS total_records

FROM analytics_skill_pair_summary

UNION ALL

SELECT
    'analytics_role_skill_pair_summary',
    COUNT(*)

FROM analytics_role_skill_pair_summary;


-- END OF ANALYTICAL SUMMARY TABLE SCHEMA