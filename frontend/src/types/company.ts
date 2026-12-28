export type CompanySort = "demand" | "fresher_jobs" | "fresher_percentage" | "average_salary" | "median_salary" | "salary_coverage";

export interface CompanyItem {
    company_id: number;
    company_name: string;
    company_rank: number;
    total_jobs: number;
    role_categories: number;
    locations: number;
    fresher_jobs: number;
    early_career_jobs: number;
    unknown_experience_jobs: number;
    valid_salary_jobs: number;
    meets_minimum_salary_sample: boolean;
    average_salary_lpa: number | null;
    median_salary_lpa: number | null;
    remote_jobs: number;
    hybrid_jobs: number;
    onsite_jobs: number;
    market_share_percentage: number | null;
    fresher_percentage: number | null;
    early_career_percentage: number | null;
    salary_coverage_percentage: number | null;
}

export interface CompanyOverviewResponse {
    total_jobs: number;
    total_company_labels: number;
    qualifying_company_labels: number;
    qualifying_jobs: number;
    total_fresher_jobs: number;
    search: string | null;
    sort_by: string;
    min_jobs: number;
    min_salary_samples: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_more: boolean;
    companies: CompanyItem[];
}

export interface CompanyRoleItem {
    role_id: number;
    role_name: string;
    role_rank: number;
    job_count: number;
    fresher_jobs: number;
    share_percentage: number;
}

export interface CompanyLocationItem {
    location_id: number | null;
    city_name: string;
    location_rank: number;
    job_count: number;
    fresher_jobs: number;
    share_percentage: number;
}

export interface CompanySkillItem {
    skill_id: number;
    skill_name: string;
    skill_rank: number;
    jobs_requiring_skill: number;
    fresher_jobs: number;
    demand_percentage: number;
}

export interface CompanyProfileResponse {
    company_id: number;
    company_name: string;
    total_jobs: number;
    role_categories: number;
    locations: number;
    fresher_jobs: number;
    early_career_jobs: number;
    fresher_percentage: number | null;
    valid_salary_jobs: number;
    salary_coverage_percentage: number | null;
    min_salary_samples: number;
    meets_minimum_salary_sample: boolean;
    average_salary_lpa: number | null;
    median_salary_lpa: number | null;
    remote_jobs: number;
    hybrid_jobs: number;
    onsite_jobs: number;
    jobs_with_recorded_skills: number;
    unique_skill_labels: number;
    skill_coverage_percentage: number | null;
    roles: CompanyRoleItem[];
    location_items: CompanyLocationItem[];
    skills: CompanySkillItem[];
}
