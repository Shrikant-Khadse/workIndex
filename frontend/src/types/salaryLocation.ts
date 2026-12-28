import type { LocationItem } from "./dashboard";

export interface SalaryStatusItem {
    status: string;
    job_count: number;
    percentage: number | null;
}

export interface SalaryBandItem {
    band_id: number;
    label: string;
    minimum_lpa: number | null;
    maximum_lpa: number | null;
    job_count: number;
    percentage: number | null;
}

export interface SalaryOverviewResponse {
    total_jobs: number;
    valid_salary_jobs: number;
    jobs_without_valid_salary: number;
    salary_coverage_percentage: number | null;
    average_salary_lpa: number | null;
    median_salary_lpa: number | null;
    minimum_salary_lpa: number | null;
    maximum_salary_lpa: number | null;
    salary_status_distribution: SalaryStatusItem[];
    salary_band_distribution: SalaryBandItem[];
}

export type SalaryGroup = "role" | "location" | "work_mode";
export type SalarySort = "median" | "average" | "coverage" | "demand";

export interface SalaryComparisonItem {
    group_key: string;
    group_label: string;
    total_jobs: number;
    valid_salary_jobs: number;
    salary_coverage_percentage: number | null;
    meets_minimum_sample: boolean;
    average_salary_lpa: number | null;
    median_salary_lpa: number | null;
    minimum_salary_lpa: number | null;
    maximum_salary_lpa: number | null;
    q1_salary_lpa: number | null;
    q3_salary_lpa: number | null;
}

export interface SalaryComparisonResponse {
    total_jobs: number;
    total_groups: number;
    groups_meeting_minimum_sample: number;
    group_by: string;
    sort_by: string;
    min_salary_samples: number;
    items: SalaryComparisonItem[];
}

export type LocationSort = "demand" | "fresher_jobs" | "fresher_percentage" | "remote_jobs" | "salary_coverage";

export interface LocationAnalytics extends LocationItem {
    location_rank: number;
    company_labels: number;
    role_categories: number;
    early_career_jobs: number;
    unknown_experience_jobs: number;
    valid_salary_jobs: number;
    remote_jobs: number;
    hybrid_jobs: number;
    onsite_jobs: number;
    market_share_percentage: number | null;
    fresher_percentage: number | null;
    fresher_market_share_percentage: number | null;
    early_career_percentage: number | null;
    salary_coverage_percentage: number | null;
}

export interface LocationAnalyticsResponse {
    total_jobs: number;
    total_location_labels: number;
    total_groups: number;
    qualifying_groups: number;
    total_fresher_jobs: number;
    total_remote_jobs: number;
    remote_location_label_jobs: number;
    sort_by: string;
    min_jobs: number;
    locations: LocationAnalytics[];
}

export interface LocationRoleItem {
    location_id: number | null;
    city_name: string;
    role_id: number;
    role_name: string;
    role_rank: number;
    location_total_jobs: number;
    role_jobs: number;
    fresher_jobs: number;
    role_share_percentage: number;
}

export interface LocationSkillItem {
    location_id: number | null;
    city_name: string;
    skill_id: number;
    skill_name: string;
    skill_rank: number;
    location_total_jobs: number;
    jobs_requiring_skill: number;
    fresher_jobs: number;
    demand_percentage: number;
}

export interface LocationBreakdownResponse {
    total_jobs: number;
    total_groups: number;
    qualifying_groups: number;
    qualifying_jobs: number;
    top_n: number;
    min_jobs: number;
    role_items: LocationRoleItem[];
    skill_items: LocationSkillItem[];
}
