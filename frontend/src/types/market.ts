import type { RoleSummary, SkillDemand } from "./dashboard";

export interface RoleAnalytics extends RoleSummary {
    company_labels: number;
    locations: number;
    early_career_jobs: number;
    unknown_experience_jobs: number;
    valid_salary_jobs: number;
    average_salary_lpa: number | null;
    remote_jobs: number;
    hybrid_jobs: number;
    onsite_jobs: number;
    early_career_percentage: number;
    salary_coverage_percentage: number;
    demand_rank: number;
}

export interface RoleAnalyticsResponse {
    total_jobs: number;
    total_roles: number;
    roles: RoleAnalytics[];
}

export interface RoleSkill {
    role_id: number;
    role_name: string;
    skill_id: number;
    skill_name: string;
    skill_rank: number;
    jobs_requiring_skill: number;
    demand_percentage: number;
}

export interface SkillAnalytics extends SkillDemand {
    skill_rank: number;
    fresher_jobs: number;
    fresher_percentage: number;
    valid_salary_jobs: number;
    salary_coverage_percentage: number;
    average_salary_lpa: number | null;
}

export interface SkillAnalyticsResponse {
    total_jobs: number;
    jobs_with_skills: number;
    unique_skills: number;
    skill_relationships: number;
    skill_coverage_percentage: number | null;
    average_skills_per_job: number | null;
    skills: SkillAnalytics[];
}

export type PairSort = "demand" | "lift" | "salary";

export interface SkillPair {
    skill_one_id: number;
    skill_two_id: number;
    skill_one: string;
    skill_two: string;
    pair_jobs: number;
    support_percentage: number;
    eligible_pair_jobs: number;
    association_support_percentage: number | null;
    confidence_one_to_two: number | null;
    confidence_two_to_one: number | null;
    lift: number | null;
    salary_sample_size: number;
    salary_coverage_percentage: number;
    average_salary_lpa: number | null;
    minimum_salary_lpa: number | null;
    maximum_salary_lpa: number | null;
}

export interface SkillPairResponse {
    total_jobs: number;
    jobs_with_recorded_skills: number;
    source: string;
    sort_by: string;
    items: SkillPair[];
}

export interface RolePair {
    role_id: number;
    role_name: string;
    pair_rank: number;
    skill_one_id: number;
    skill_two_id: number;
    skill_one: string;
    skill_two: string;
    pair_jobs: number;
    support_percentage: number;
}

export interface RolePairResponse {
    total_jobs: number;
    total_roles: number;
    source: string;
    items: RolePair[];
}
