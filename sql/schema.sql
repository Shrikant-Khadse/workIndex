
-- ==========================================
-- PROJECT: FRESHERHIRE INTELLIGENCE
-- DATABASE: fresherhire_db
-- VERSION: MySQL 8.0
-- ==========================================

CREATE DATABASE IF NOT EXISTS fresherhire_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE fresherhire_db;


-- ==========================================
-- 1. COMPANIES
-- ==========================================

CREATE TABLE IF NOT EXISTS companies (
    company_id INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(512) NOT NULL,

    UNIQUE KEY uq_company_name (company_name)
);


-- ==========================================
-- 2. ROLES
-- ==========================================

CREATE TABLE IF NOT EXISTS roles (
    role_id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(150) NOT NULL UNIQUE
);


-- ==========================================
-- 3. LOCATIONS
-- ==========================================

CREATE TABLE IF NOT EXISTS locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(255) NOT NULL UNIQUE
);


-- ==========================================
-- 4. SKILLS
-- ==========================================

CREATE TABLE IF NOT EXISTS skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    skill_name VARCHAR(512) NOT NULL UNIQUE
);


-- ==========================================
-- 5. JOB POSTINGS
-- ==========================================

CREATE TABLE IF NOT EXISTS job_postings (

    job_id INT PRIMARY KEY,

    company_id INT NOT NULL,
    role_id INT NOT NULL,
    location_id INT NULL,

    job_title VARCHAR(512) NOT NULL,
    company_rating DECIMAL(4,2),
    company_size_bucket VARCHAR(100),

    location_raw TEXT,
    scraped_city VARCHAR(150),

    experience_raw VARCHAR(255),
    experience_min_yrs DECIMAL(5,2),
    experience_max_yrs DECIMAL(5,2),
    experience_known BOOLEAN NOT NULL,
    experience_tier VARCHAR(100),

    is_fresher_friendly BOOLEAN NULL,
    is_early_career BOOLEAN NULL,
    is_senior BOOLEAN NULL,
    fresher_eligibility VARCHAR(50),

    salary_raw VARCHAR(255),
    salary_min_lpa DECIMAL(10,2),
    salary_max_lpa DECIMAL(10,2),
    salary_midpoint_lpa DECIMAL(10,2),
    salary_valid BOOLEAN NOT NULL,
    salary_status VARCHAR(100),
    salary_tier VARCHAR(100),

    skills_count INT,
    skills_known BOOLEAN,
    skill_domain VARCHAR(150),

    work_mode VARCHAR(50),
    job_description MEDIUMTEXT,
    job_url TEXT,

    posted_date_raw VARCHAR(255),
    days_since_posted DECIMAL(8,2),
    scraped_at DATE,
    data_source VARCHAR(150),

    CONSTRAINT fk_job_company
        FOREIGN KEY (company_id)
        REFERENCES companies(company_id),

    CONSTRAINT fk_job_role
        FOREIGN KEY (role_id)
        REFERENCES roles(role_id),

    CONSTRAINT fk_job_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT chk_experience_range
        CHECK (
            experience_min_yrs >= 0
            AND experience_max_yrs >= experience_min_yrs
        ),

    CONSTRAINT chk_salary_range
        CHECK (
            salary_min_lpa > 0
            AND salary_max_lpa >= salary_min_lpa
        ),

    INDEX idx_job_role (role_id),
    INDEX idx_job_company (company_id),
    INDEX idx_job_location (location_id),
    INDEX idx_job_fresher (is_fresher_friendly),
    INDEX idx_job_early_career (is_early_career),
    INDEX idx_job_work_mode (work_mode),
    INDEX idx_job_experience (experience_min_yrs),
    INDEX idx_job_salary (salary_midpoint_lpa),
    INDEX idx_job_salary_valid (salary_valid),
    INDEX idx_job_scraped_at (scraped_at)
);


-- ==========================================
-- 6. JOB-SKILL RELATIONSHIP
-- ==========================================

CREATE TABLE IF NOT EXISTS job_skills (

    job_id INT NOT NULL,
    skill_id INT NOT NULL,

    PRIMARY KEY (job_id, skill_id),

    CONSTRAINT fk_skill_job
        FOREIGN KEY (job_id)
        REFERENCES job_postings(job_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_skill_master
        FOREIGN KEY (skill_id)
        REFERENCES skills(skill_id),

    INDEX idx_skill_lookup (skill_id)
);


-- ==========================================
-- 7. DATASET METADATA
-- ==========================================

CREATE TABLE IF NOT EXISTS dataset_metadata (

    metadata_id INT AUTO_INCREMENT PRIMARY KEY,

    dataset_name VARCHAR(255) NOT NULL,
    source_name VARCHAR(255),
    source_url TEXT,

    original_records INT,
    cleaned_records INT,

    snapshot_date DATE,
    license_status VARCHAR(100),
    limitations TEXT,

    imported_at TIMESTAMP
        DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- 8. VERIFY DATABASE
-- ==========================================

SHOW TABLES;
