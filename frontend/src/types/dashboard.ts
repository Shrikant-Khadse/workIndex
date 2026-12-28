export type CareerStage = "all" | "fresher" | "early_career" | "experienced" | "unknown";

export interface DashboardOverview {
    total_jobs: number;
    company_labels: number;
    role_categories: number;
    locations: number;
    fresher_jobs: number;
    early_career_jobs: number;
    unknown_experience_jobs: number;
    valid_salary_jobs: number;
    average_salary_lpa: number | null;
    median_salary_lpa: number | null;
    remote_jobs: number;
    hybrid_jobs: number;
    onsite_jobs: number;
    fresher_percentage: number | null;
    early_career_percentage: number | null;
    valid_salary_percentage: number | null;
}

export interface RoleSummary {
    role_id: number;
    role_name: string;
    total_jobs: number;
    fresher_jobs: number;
    median_salary_lpa: number | null;
    market_share_percentage: number;
    fresher_percentage: number;
}

export interface RoleOverviewResponse {
    total_jobs: number;
    total_roles: number;
    roles: RoleSummary[];
}

export interface SkillDemand {
    skill_id: number;
    skill_name: string;
    jobs_requiring_skill: number;
    demand_percentage: number;
}

export interface SkillOverviewResponse {
    total_jobs: number;
    jobs_with_skills: number;
    unique_skills: number;
    skill_relationships: number;
    skill_coverage_percentage: number | null;
    skills: SkillDemand[];
}

export interface LocationItem {
    location_id: number | null;
    city_name: string;
    is_remote_label: boolean;
    total_jobs: number;
    fresher_jobs: number;
}

export interface LocationOverviewResponse {
    total_jobs: number;
    total_location_labels: number;
    locations: LocationItem[];
}
