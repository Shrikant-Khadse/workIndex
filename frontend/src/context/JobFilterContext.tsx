import { createContext, useContext, useMemo, useState } from "react";
import type { ReactNode } from "react";
import type { QueryValue } from "../api/client";
import {
    DEFAULT_FILTERS,
    countActiveFilters,
    toJobQuery,
} from "../types/filters";
import type { JobFilterState } from "../types/filters";

interface JobFilterContextValue {
    filters: JobFilterState;
    setFilters: (next: JobFilterState) => void;
    resetFilters: () => void;
    params: Record<string, QueryValue>;
    activeCount: number;
}

const JobFilterContext = createContext<JobFilterContextValue | null>(null);

export function JobFilterProvider({ children }: { children: ReactNode }) {
    const [filters, setFilters] = useState<JobFilterState>({...DEFAULT_FILTERS});

    const value = useMemo<JobFilterContextValue>(() => ({
        filters,
        setFilters,
        resetFilters: () => setFilters({...DEFAULT_FILTERS}),
        params: toJobQuery(filters),
        activeCount: countActiveFilters(filters),
    }), [filters]);

    return <JobFilterContext.Provider value={value}>{children}</JobFilterContext.Provider>;
}

export function useJobFilters() {
    const context = useContext(JobFilterContext);
    if (context === null) {
        throw new Error("useJobFilters must be used inside JobFilterProvider");
    }
    return context;
}
