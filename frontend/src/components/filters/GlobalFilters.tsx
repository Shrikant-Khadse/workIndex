import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useDashboardSnapshot } from "../../api/dashboardSnapshot";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, Search, SlidersHorizontal } from "lucide-react";
import { apiGet } from "../../api/client";
import { useJobFilters } from "../../context/JobFilterContext";
import type { CareerStage } from "../../types/dashboard";
import { DEFAULT_FILTERS } from "../../types/filters";
import type { FilterOptions, IdOption, JobFilterState, SearchOptions, WorkMode } from "../../types/filters";
import "../../styles/global-filters.css";

function SearchFilter({
    kind, label, selected, onSelect,
}: {
    kind: "companies" | "skills";
    label: string;
    selected: IdOption | null;
    onSelect: (option: IdOption | null) => void;
}) {
    const [search, setSearch] = useState("");
    const [debouncedSearch, setDebouncedSearch] = useState("");

    useEffect(() => {
        const timer = window.setTimeout(() => setDebouncedSearch(search.trim()), 300);
        return () => window.clearTimeout(timer);
    }, [search]);

    const query = useQuery({
        queryKey: ["filter-options", kind, debouncedSearch],
        queryFn: ({signal}) => apiGet<SearchOptions>(
            `/filters/${kind}`, {search: debouncedSearch, limit: 20, offset: 0}, signal
        ),
        staleTime: 60_000,
    });

    const items = query.data?.items ?? [];
    const choices = selected && !items.some(item => item.value === selected.value)
        ? [selected, ...items] : items;

    return (
        <div className="gf-search-field">
            <label className="gf-field">
                <span>{label}</span>
                <div className="gf-search-input">
                    <Search size={15} aria-hidden="true"/>
                    <input
                        type="search"
                        maxLength={100}
                        value={search}
                        placeholder={`Search ${kind}…`}
                        onChange={event => setSearch(event.target.value)}
                    />
                </div>
            </label>
            <label className="gf-field">
                <span className="gf-visually-hidden">Select {label.toLowerCase()}</span>
                <select
                    value={selected?.value ?? ""}
                    onChange={event => onSelect(choices.find(item => item.value === Number(event.target.value)) ?? null)}
                    disabled={query.isPending && !selected}
                >
                    <option value="">All {kind}</option>
                    {choices.map(item => <option key={item.value} value={item.value}>{item.label} ({item.job_count.toLocaleString("en-IN")})</option>)}
                </select>
            </label>
            {query.isFetching && <span className="gf-help" role="status">Searching…</span>}
            {query.isError && <span className="gf-help gf-error" role="alert">Could not load results. <button type="button" onClick={() => void query.refetch()}>Retry</button></span>}
            {!query.isFetching && !query.isError && items.length === 0 && <span className="gf-help">No matching options.</span>}
            {query.data?.has_more && !query.isFetching && <span className="gf-help">Refine your search to find more.</span>}
        </div>
    );
}

function equalFilters(a: JobFilterState, b: JobFilterState) {
    return (
        a.role_id === b.role_id && a.location_id === b.location_id &&
        a.company?.value === b.company?.value && a.skill?.value === b.skill?.value &&
        a.career_stage === b.career_stage && a.work_mode === b.work_mode &&
        a.min_salary_lpa === b.min_salary_lpa && a.max_salary_lpa === b.max_salary_lpa
    );
}

export default function GlobalFilters() {
    const {filters, setFilters, resetFilters, activeCount} = useJobFilters();
    const [draft, setDraft] = useState<JobFilterState>({...filters});
    const [advanced, setAdvanced] = useState(Boolean(filters.company || filters.skill || filters.min_salary_lpa !== null || filters.max_salary_lpa !== null));
    const [validationError, setValidationError] = useState("");
    const [searchResetId, setSearchResetId] = useState(0);
    const optionsQuery = useQuery({
        queryKey: ["filter-options", "global"],
        queryFn: ({signal}) => apiGet<FilterOptions>("/filters/options", {}, signal),
        staleTime: 5 * 60_000,
    });

    const snapshot = useDashboardSnapshot();
    const options = optionsQuery.data ?? snapshot.data?.filters;
    const dirty = !equalFilters(draft, filters);
    const update = <K extends keyof JobFilterState,>(key: K, value: JobFilterState[K]) => {
        setDraft(previous => ({...previous, [key]: value}));
        setValidationError("");
    };

    useEffect(() => { setDraft({...filters}); }, [filters]);

    function apply(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        const min = draft.min_salary_lpa;
        const max = draft.max_salary_lpa;
        if ((min !== null && (!Number.isFinite(min) || min < 0)) || (max !== null && (!Number.isFinite(max) || max < 0))) {
            setValidationError("Salary bounds must be non-negative numbers.");
            setAdvanced(true);
            return;
        }
        if (min !== null && max !== null && min > max) {
            setValidationError("Minimum salary cannot exceed maximum salary.");
            setAdvanced(true);
            return;
        }
        setFilters({...draft});
        setValidationError("");
    }

    function reset() {
        setDraft({...DEFAULT_FILTERS});
        setValidationError("");
        setSearchResetId(previous => previous + 1);
        resetFilters();
    }

    return (
        <form className="premium-card global-filter-panel" onSubmit={apply}>
            <div className="gf-heading">
                <div><SlidersHorizontal size={17} aria-hidden="true"/><h2>Market filters</h2><span className="gf-count">{activeCount} active</span></div>
                <button type="button" className="gf-more" aria-expanded={advanced} aria-controls="advanced-job-filters" onClick={() => setAdvanced(previous => !previous)}>
                    More filters {advanced ? <ChevronUp size={15}/> : <ChevronDown size={15}/>}
                </button>
            </div>

            {!options && (optionsQuery.isPending || snapshot.isPending) && <p className="gf-help" role="status">Loading filter options…</p>}
            {!options && !snapshot.isPending && optionsQuery.isError && <p className="gf-help gf-error" role="alert">Filter options could not be loaded. <button type="button" onClick={() => void optionsQuery.refetch()}>Retry</button></p>}

            <div className="gf-main-grid">
                <label className="gf-field">
                    <span>Role</span>
                    <select aria-label="Role" value={draft.role_id ?? ""} onChange={event => update("role_id", event.target.value ? Number(event.target.value) : null)} disabled={!options}>
                        <option value="">All roles</option>
                        {options?.roles.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}
                    </select>
                </label>
                <label className="gf-field">
                    <span>Location</span>
                    <select aria-label="Location" value={draft.location_id ?? ""} onChange={event => update("location_id", event.target.value ? Number(event.target.value) : null)} disabled={!options}>
                        <option value="">All locations</option>
                        {options?.locations.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}
                    </select>
                </label>
                <label className="gf-field">
                    <span>Experience</span>
                    <select aria-label="Experience" value={draft.career_stage} onChange={event => update("career_stage", event.target.value as CareerStage)} disabled={!options}>
                        {!options && <option value={draft.career_stage}>{draft.career_stage === "all" ? "All experience levels" : draft.career_stage}</option>}
                        {options?.career_stages.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}
                    </select>
                </label>
                <label className="gf-field">
                    <span>Work mode</span>
                    <select aria-label="Work mode" value={draft.work_mode} onChange={event => update("work_mode", event.target.value as WorkMode | "")} disabled={!options}>
                        <option value="">All work modes</option>
                        {options?.work_modes.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}
                    </select>
                </label>
            </div>

            {advanced && (
                <div className="gf-advanced" id="advanced-job-filters">
                    <SearchFilter key={`companies-${searchResetId}`} kind="companies" label="Company" selected={draft.company} onSelect={value => update("company", value)}/>
                    <SearchFilter key={`skills-${searchResetId}`} kind="skills" label="Skill" selected={draft.skill} onSelect={value => update("skill", value)}/>
                    <div className="gf-salary">
                        <label className="gf-field">
                            <span>Minimum salary (LPA)</span>
                            <input type="number" min="0" step="any" placeholder="No minimum" value={draft.min_salary_lpa ?? ""} onChange={event => update("min_salary_lpa", event.target.value === "" ? null : Number(event.target.value))}/>
                        </label>
                        <label className="gf-field">
                            <span>Maximum salary (LPA)</span>
                            <input type="number" min="0" step="any" placeholder="No maximum" value={draft.max_salary_lpa ?? ""} onChange={event => update("max_salary_lpa", event.target.value === "" ? null : Number(event.target.value))}/>
                        </label>
                        <p className="gf-help">Salary filters exclude postings without valid salary ranges.</p>
                        {options?.salary.minimum_lpa != null && options.salary.maximum_lpa != null && <p className="gf-help">Dataset salary midpoints: ₹{options.salary.minimum_lpa}–₹{options.salary.maximum_lpa} LPA.</p>}
                    </div>
                </div>
            )}

            {validationError && <p className="gf-error" role="alert">{validationError}</p>}

            <div className="gf-footer">
                <span className="gf-help" role="status">{dirty ? "Changes not applied" : activeCount ? "Filters applied" : "Showing the complete dataset"}</span>
                <div className="gf-actions">
                    <button type="button" className="ui-button ui-button-secondary" disabled={!dirty && activeCount === 0} onClick={reset}>Reset</button>
                    <button type="submit" className="ui-button ui-button-primary" disabled={!dirty}>Apply filters</button>
                </div>
            </div>
        </form>
    );
}
