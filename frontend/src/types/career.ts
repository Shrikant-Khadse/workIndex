import type { CareerStage } from "./dashboard";
import type { WorkMode } from "./filters";

export type SkillGapSort = "demand" | "match_gain" | "threshold_gain";

export interface CareerMatchRequest {
    role_id?: number | null;
    location_id?: number | null;
    company_id?: number | null;
    skill_id?: number | null;
    career_stage?: CareerStage;
    work_mode?: WorkMode | null;
    min_salary_lpa?: number | null;
    max_salary_lpa?: number | null;
    selected_skill_ids: number[];
    min_match_percentage: number;
    top_n: number;
}

export interface SkillGapRequest extends CareerMatchRequest {
    min_skill_jobs: number;
    sort_by: SkillGapSort;
}

export interface CareerSkillItem {
    skill_id: number;
    skill_name: string;
}

export interface CareerMatchItem {
    match_rank: number;
    job_id: number;
    job_title: string;
    company_id: number;
    company_name: string;
    role_id: number;
    role_name: string;
    location_id: number | null;
    city_name: string;
    work_mode: string | null;
    is_fresher_friendly: boolean | null;
    salary_midpoint_lpa: number | null;
    recorded_skill_count: number;
    matched_skill_count: number;
    missing_skill_count: number;
    match_percentage: number;
    matched_skills: CareerSkillItem[];
    missing_skills: CareerSkillItem[];
}

export interface MatchBandItem {
    label: string;
    job_count: number;
}

export interface CareerMatchResponse {
    total_jobs: number;
    jobs_with_recorded_skills: number;
    jobs_without_recorded_skills: number;
    jobs_with_any_match: number;
    full_match_jobs: number;
    qualifying_jobs: number;
    average_match_percentage: number | null;
    min_match_percentage: number;
    selected_skills: CareerSkillItem[];
    match_distribution: MatchBandItem[];
    matches: CareerMatchItem[];
}

export interface SkillGapItem {
    priority_rank: number;
    skill_id: number;
    skill_name: string;
    jobs_requiring_skill: number;
    demand_percentage: number;
    affected_jobs_with_existing_match: number;
    newly_reaching_threshold_jobs: number;
    newly_full_match_jobs: number;
    potential_average_gain_pp: number;
    potential_average_match_percentage: number;
    potential_qualifying_jobs: number;
}

export interface SkillGapResponse {
    total_jobs: number;
    jobs_with_recorded_skills: number;
    jobs_without_recorded_skills: number;
    jobs_with_any_match: number;
    current_qualifying_jobs: number;
    current_average_match_percentage: number | null;
    target_match_percentage: number;
    qualifying_skill_labels: number;
    min_skill_jobs: number;
    sort_by: string;
    selected_skills: CareerSkillItem[];
    recommendations: SkillGapItem[];
}
