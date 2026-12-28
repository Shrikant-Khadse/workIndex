export type JobSort = "job_id" | "title" | "salary_high" | "salary_low" | "experience_low";

export interface JobSkillItem {
    skill_id: number;
    skill_name: string;
}

export interface JobListItem {
    job_id: number;
    job_title: string;
    company_id: number;
    company_name: string;
    role_id: number;
    role_name: string;
    location_id: number | null;
    city_name: string;
    work_mode: string | null;
    experience_known: boolean;
    experience_min_yrs: number | null;
    experience_max_yrs: number | null;
    is_fresher_friendly: boolean | null;
    is_early_career: boolean | null;
    salary_valid: boolean;
    salary_status: string | null;
    salary_min_lpa: number | null;
    salary_max_lpa: number | null;
    salary_midpoint_lpa: number | null;
    scraped_at: string | null;
    recorded_skill_count: number;
    skills: JobSkillItem[];
}

export interface JobDetailResponse extends JobListItem {
    job_description: string | null;
    job_url: string | null;
    experience_raw: string | null;
    salary_raw: string | null;
    posted_date_raw: string | null;
    data_source: string | null;
}

export interface JobExplorerResponse {
    total_jobs: number;
    fresher_jobs: number;
    valid_salary_jobs: number;
    search: string | null;
    sort_by: string;
    valid_salary_only: boolean;
    page: number;
    page_size: number;
    total_pages: number;
    has_more: boolean;
    jobs: JobListItem[];
}
