import { useQuery } from "@tanstack/react-query";

import type {
    DashboardOverview,
    SkillOverviewResponse,
    LocationOverviewResponse
} from "../types/dashboard";

import type { FilterOptions } from "../types/filters";

import type { RoleAnalyticsResponse } from "../types/market";
import type { SalaryOverviewResponse } from "../types/salaryLocation";

export interface DashboardSnapshot {
    overview: DashboardOverview;
    roles: RoleAnalyticsResponse;
    skills: SkillOverviewResponse;
    locations: LocationOverviewResponse;
    salary: SalaryOverviewResponse;
    filters: FilterOptions;
    generated_at: string;
}

async function loadDashboardSnapshot(
    signal: AbortSignal
): Promise<DashboardSnapshot> {

    const response = await fetch(
        "/data/dashboard-snapshot.json",
        { signal }
    );

    if (!response.ok) {
        throw new Error("Dashboard snapshot unavailable");
    }

    const snapshot = await response.json();

    if (
        !snapshot?.overview?.total_jobs ||
        !Array.isArray(snapshot.roles?.roles) ||
        !Array.isArray(snapshot.skills?.skills) ||
        !Array.isArray(snapshot.locations?.locations) ||
        !Array.isArray(snapshot.salary?.salary_band_distribution) ||
        !Array.isArray(snapshot.filters?.roles) ||
        !Array.isArray(snapshot.filters?.locations) ||
        !Array.isArray(snapshot.filters?.career_stages) ||
        !Array.isArray(snapshot.filters?.work_modes) ||
        !snapshot.filters?.salary
    ) {
        throw new Error("Invalid dashboard snapshot");
    }

    return snapshot;
}

export function useDashboardSnapshot() {
    return useQuery({
        queryKey: ["dashboard-snapshot"],
        queryFn: ({ signal }) => loadDashboardSnapshot(signal),
        staleTime: Infinity,
        gcTime: 30 * 60 * 1000,
        retry: false,
        refetchOnWindowFocus: false
    });
}
