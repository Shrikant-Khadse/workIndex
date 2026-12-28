import type { CareerStage } from "./dashboard";
import type { QueryValue } from "../api/client";

export type WorkMode = "On-site" | "Remote" | "Hybrid";

export interface IdOption {
    value: number;
    label: string;
    job_count: number;
}

export interface TextOption {
    value: string;
    label: string;
    job_count: number;
}

export interface FilterOptions {
    roles: IdOption[];
    locations: IdOption[];
    work_modes: TextOption[];
    career_stages: TextOption[];
    salary: {
        minimum_lpa: number | null;
        maximum_lpa: number | null;
        valid_salary_jobs: number;
    };
    snapshot_start: string | null;
    snapshot_end: string | null;
}

export interface SearchOptions {
    items: IdOption[];
    limit: number;
    offset: number;
    has_more: boolean;
}

export interface JobFilterState {
    role_id: number | null;
    location_id: number | null;
    company: IdOption | null;
    skill: IdOption | null;
    career_stage: CareerStage;
    work_mode: WorkMode | "";
    min_salary_lpa: number | null;
    max_salary_lpa: number | null;
}

export const DEFAULT_FILTERS: JobFilterState = {
    role_id: null,
    location_id: null,
    company: null,
    skill: null,
    career_stage: "all",
    work_mode: "",
    min_salary_lpa: null,
    max_salary_lpa: null,
};

export function toJobQuery(filters: JobFilterState): Record<string, QueryValue> {
    return {
        role_id: filters.role_id,
        location_id: filters.location_id,
        company_id: filters.company?.value,
        skill_id: filters.skill?.value,
        career_stage: filters.career_stage,
        work_mode: filters.work_mode || undefined,
        min_salary_lpa: filters.min_salary_lpa,
        max_salary_lpa: filters.max_salary_lpa,
    };
}

export function countActiveFilters(filters: JobFilterState): number {
    return [
        filters.role_id !== null,
        filters.location_id !== null,
        filters.company !== null,
        filters.skill !== null,
        filters.career_stage !== "all",
        filters.work_mode !== "",
        filters.min_salary_lpa !== null,
        filters.max_salary_lpa !== null,
    ].filter(Boolean).length;
}
