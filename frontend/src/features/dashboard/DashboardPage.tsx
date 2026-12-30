import { useState, type CSSProperties, type ReactNode } from "react";
import { useDashboardSnapshot } from "../../api/dashboardSnapshot";
import { useQuery } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import { Link } from "react-router-dom";
import { ArrowUpRight, ChevronLeft, ChevronRight, RefreshCw, Briefcase, Building2, MapPin, GraduationCap } from "lucide-react";
import { apiGet } from "../../api/client";
import type { QueryValue } from "../../api/client";
import { useJobFilters } from "../../context/JobFilterContext";
import GlobalFilters from "../../components/filters/GlobalFilters";
import type { DashboardOverview, RoleSummary, SkillOverviewResponse, LocationOverviewResponse } from "../../types/dashboard";
import type { RoleAnalyticsResponse } from "../../types/market";
import type { SalaryOverviewResponse } from "../../types/salaryLocation";
import "../../styles/dashboard.css";

const num = (value: number) => value.toLocaleString("en-IN");
const pct = (value: number | null) => value === null ? "—" : `${value.toFixed(2)}%`;
const salary = (value: number | null) => value === null ? "—" : `₹${value.toLocaleString("en-IN", {maximumFractionDigits: 2})} LPA`;
const bound = (n: number) => Math.max(0, Math.min(100, n));

async function fetchExecutiveDashboard(params: Record<string, QueryValue>, signal: AbortSignal) {
    const [overview, roles, skills, locations] = await Promise.all([
        apiGet<DashboardOverview>("/dashboard/overview", params, signal),
        apiGet<RoleAnalyticsResponse>("/roles/overview", params, signal),
        apiGet<SkillOverviewResponse>("/skills/overview", {...params, top_n: 6}, signal),
        apiGet<LocationOverviewResponse>("/locations/overview", params, signal),
    ]);
    return {overview, roles, skills, locations};
}

function Panel({ title, to, children, className = "", detail }: {title: string; to: string; children: ReactNode; className?: string; detail?: string}) {
    return <section className={`dash-panel ${className}`}>
        <div className="dash-panel-heading"><div><h2>{title}</h2>{detail && <p>{detail}</p>}</div><Link className="dash-icon-button" to={to} aria-label={`Open ${title}`} title={`Open ${title}`}><ArrowUpRight size={16}/></Link></div>
        {children}
    </section>;
}

function MiniBars({items, label}: {items: {name: string; value: number}[]; label: string}) {
    const max = Math.max(1, ...items.map(i => i.value));
    if (!items.length) return null;
    return <div className="mini-bars" role="group" aria-label={label}>
        {items.map(i => <span key={i.name} className="mini-bar" data-readout={`${i.name}: ${num(i.value)}`} aria-label={`${i.name}: ${num(i.value)}`} tabIndex={0}><i style={{height:`${i.value / max * 100}%`}}/></span>)}
    </div>;
}

function RoleCarousel({ roles }: { roles: RoleSummary[] }) {
    const [index, setIndex] = useState(0);
    const reducedMotion = useReducedMotion();
    const count = roles.length;
    const current = count ? index % count : 0;
    if (!count) return <div className="dash-empty">No roles in this selection.</div>;
    return <>
        <div className={`role-deck ${count === 1 ? "single-role" : ""}`} aria-live="polite">
            {roles.map((role, i) => {
                const offset = (i - current + count) % count;
                const active = offset === 0;
                const layer = Math.min(offset, 2);
                return <motion.article key={role.role_id} className={`role-deck-card role-deck-layer-${layer}`} aria-hidden={!active} initial={false}
                    animate={{x: layer * 17, y: layer * 5, scale: 1 - layer * 0.055, opacity: offset < 3 ? 1 : 0}}
                    transition={{duration: reducedMotion ? 0 : .35, ease: "easeOut"}} style={{zIndex: 10 - Math.min(offset,3), pointerEvents: active ? "auto" : "none"}}>
                    <div className="role-card-top"><span>{pct(role.market_share_percentage)} market share</span><Briefcase size={18} strokeWidth={1.5}/></div>
                    <h3>{role.role_name}</h3>
                    <strong className="role-count">{num(role.total_jobs)}</strong><span className="role-card-caption">Job postings</span>
                    <div className="role-card-bottom"><div><span>Fresher jobs</span><strong>{num(role.fresher_jobs)}</strong></div><div><span>Median salary</span><strong>{salary(role.median_salary_lpa)}</strong></div></div>
                </motion.article>;
            })}
        </div>
        <div className="role-carousel-controls"><button type="button" className="dash-icon-button" aria-label="Previous role" disabled={count < 2} onClick={() => setIndex((current + count - 1) % count)}><ChevronLeft size={16}/></button>
            <span>{current + 1} / {count} roles</span><button type="button" className="dash-icon-button" aria-label="Next role" disabled={count < 2} onClick={() => setIndex((current + 1) % count)}><ChevronRight size={16}/></button></div>
    </>;
}

function FresherGauge({ data }: { data: DashboardOverview }) {
    const value = bound(data.fresher_percentage ?? 0);
    const earlyOther = Math.max(0, data.early_career_jobs - data.fresher_jobs);
    const experienced = Math.max(0, data.total_jobs - data.early_career_jobs - data.unknown_experience_jobs);
    const stages = [
        {name:"Fresher",value:data.fresher_jobs,color:"var(--chart-1)"},
        {name:"Other early career",value:earlyOther,color:"var(--chart-2)"},
        {name:"Experienced",value:experienced,color:"var(--chart-3)"},
        {name:"Unknown",value:data.unknown_experience_jobs,color:"var(--chart-4)"},
    ];
    return data.total_jobs ? <>
        <div className="fresher-gauge" tabIndex={0} data-readout={`Fresher jobs · ${num(data.fresher_jobs)} of ${num(data.total_jobs)}`} role="img" aria-label={`Fresher share: ${pct(data.fresher_percentage)}`}>
            <div className="gauge-arc" style={{"--gauge-angle":`${value * 1.8}deg`} as CSSProperties}><div className="gauge-inner"/></div>
            <div className="gauge-reading"><strong>{pct(data.fresher_percentage)}</strong><span>Fresher share</span></div>
        </div>
        <div className="stage-segments" aria-label="Experience distribution">
            {stages.filter(s => s.value > 0).map(s => <span key={s.name} style={{flex:s.value,background:s.color}} data-stage={s.name} data-readout={`${s.name} · ${pct(100*s.value/data.total_jobs)}`}/>)}
        </div>
        <div className="stage-list">{stages.map(s => <div key={s.name} tabIndex={0} data-stage={s.name} data-readout={`${s.name} · ${pct(100*s.value/data.total_jobs)}`}><i style={{background:s.color}}/><span>{s.name}</span><strong>{num(s.value)}</strong></div>)}</div>
        <p className="dash-note">Early career includes fresher roles; groups above do not overlap.</p>
    </> : <div className="dash-empty">No matching postings.</div>;
}

function WorkModes({ data }: {data: DashboardOverview}) {
    const modes = [
        {name:"On-site",value:data.onsite_jobs,color:"var(--chart-1)"},
        {name:"Remote",value:data.remote_jobs,color:"var(--chart-2)"},
        {name:"Hybrid",value:data.hybrid_jobs,color:"var(--chart-3)"},
    ];
    const total = modes.reduce((sum,m) => sum + m.value,0);
    const count = 100;
    const raw = modes.map(m => total ? m.value / total * count : 0);
    const allocated = raw.map(Math.floor);
    if (total) {
        const order = raw.map((n,i) => ({i,remainder:n-allocated[i]})).sort((a,b) => b.remainder-a.remainder);
        const left = count-allocated.reduce((a,b)=>a+b,0);
        for(let i=0;i<left;i++) allocated[order[i].i]++;
    }
    return total ? <div className="work-body">
        <div className="dot-matrix" role="img" aria-label={modes.map(m=>`${m.name}: ${num(m.value)}`).join(", ")}>
            {modes.flatMap((m,i) => Array.from({length:allocated[i]},(_,j)=><span key={`${i}-${j}`} data-mode={m.name} data-readout={`${m.name} · ${num(m.value)} jobs · ${pct(100*m.value/total)}`} style={{background:m.color}}/>))}
        </div>
        <div className="mode-legend">{modes.map(m=><div key={m.name} tabIndex={0} data-mode={m.name} data-readout={`${m.name} · ${num(m.value)} jobs · ${pct(100*m.value/total)}`}><i style={{background:m.color}}/><span>{m.name}</span><strong>{num(m.value)}</strong><small>{(100*m.value/total).toFixed(1)}%</small></div>)}</div>
        <p className="dash-note">Each dot represents approximately 1% of postings.</p>
    </div> : <div className="dash-empty">No recorded work modes.</div>;
}

function SalaryChart({data, overview, loading, failed, retry}: {data?: SalaryOverviewResponse; overview:DashboardOverview; loading:boolean; failed:boolean; retry:()=>void}) {
    const bands = data?.salary_band_distribution ?? [];
    const max = Math.max(1,...bands.map(b=>b.job_count));
    return <>
        <div className="salary-title"><div><small>Median annual midpoint</small><strong>{salary(overview.median_salary_lpa)}</strong></div><div><small>Average</small><b>{salary(overview.average_salary_lpa)}</b></div></div>
        {loading ? <div className="dash-empty salary-empty">Loading salary bands…</div> : failed ? <div className="dash-empty salary-empty">Salary bands unavailable. <button type="button" onClick={retry}>Retry</button></div> : overview.valid_salary_jobs && bands.length ? <div className="salary-columns" role="group" aria-label="Advertised salary midpoint bands">
            {bands.map(b=><div key={b.band_id} tabIndex={0} className="salary-column" data-readout={`${b.label}: ${num(b.job_count)} postings`} aria-label={`${b.label}: ${num(b.job_count)} postings`}>
                <div className="salary-column-track"><i style={{height:`${b.job_count/max*100}%`}}/></div><small>{b.minimum_lpa == null ? `<${b.maximum_lpa ?? ""}` : b.maximum_lpa == null ? `${b.minimum_lpa}+` : `${b.minimum_lpa}–${b.maximum_lpa}`}</small>
            </div>)}
        </div> : <div className="dash-empty salary-empty">No valid salary records in this selection.</div>}
        {overview.valid_salary_jobs > 0 && bands.length > 0 && !failed && <p className="dash-note">Annual salary bands (LPA)</p>}
        <div className="salary-coverage"><span>{num(overview.valid_salary_jobs)} valid records</span><strong>{pct(overview.valid_salary_percentage)} coverage</strong></div>
        <div className="dash-progress" role="progressbar" aria-label="Salary coverage" aria-valuemin={0} aria-valuemax={100} aria-valuenow={bound(overview.valid_salary_percentage ?? 0)}><span style={{width:`${bound(overview.valid_salary_percentage ?? 0)}%`}}/></div>
    </>;
}

export default function DashboardPage() {
    const {params, activeCount} = useJobFilters();
    const snapshot = useDashboardSnapshot();
    const saved = activeCount === 0 ? snapshot.data : undefined;
    const query = useQuery({queryKey:["executive-dashboard",params],queryFn:({signal})=>fetchExecutiveDashboard(params,signal)});
    const salaryQuery = useQuery({queryKey:["dashboard-salary-bands",params],queryFn:({signal})=>apiGet<SalaryOverviewResponse>("/salary/overview",params,signal)});
    const data = query.data ?? saved;
    const salaryData = salaryQuery.data ?? saved?.salary;
    const usingSaved = saved && (!query.data || !salaryQuery.data);
    const overview = data?.overview;
    const cities = data?.locations.locations.filter(c=>!c.is_remote_label && c.location_id!==null).slice(0,5) ?? [];
    const maxCity = Math.max(1,...cities.map(c=>c.total_jobs));
    const skills = data?.skills.skills ?? [];
    const maxSkill = Math.max(1,...skills.map(s=>s.jobs_requiring_skill));
    const refreshing = query.isFetching || salaryQuery.isFetching;
    return <div className="executive-dashboard">
        <header className="dash-heading"><div><h1>Market overview</h1><p>Hiring demand, fresher opportunities and skills across the Indian tech market.</p></div>
            <button type="button" className="ui-button ui-button-secondary" disabled={refreshing} onClick={()=>{void query.refetch();void salaryQuery.refetch();}}><RefreshCw size={15} className={refreshing?"animate-spin":""}/>{refreshing?"Refreshing…":"Refresh"}</button>
        </header>
        <GlobalFilters/>
        {usingSaved && <p className="dash-note" role="status">
            {query.isError || salaryQuery.isError
                ? "Showing saved data for unavailable results. Select Refresh to retry."
                : "Showing saved data while the dashboard updates."}
        </p>}
        {!data && (query.isPending || (activeCount === 0 && snapshot.isPending)) && <div className="premium-card page-message" role="status">Loading the market dashboard…</div>}
        {!data && (activeCount > 0 || !snapshot.isPending) && query.isError && <div className="premium-card page-message" role="alert"><strong>Unable to load dashboard data.</strong><p>Please select Refresh to retry.</p></div>}
        {data && overview && <>
            <div className="dash-kpis">
                {[
                    {label:"Total job postings",value:overview.total_jobs,note:`${overview.role_categories} role categories`,Icon:Briefcase,key:"total_jobs" as const},
                    {label:"Fresher jobs",value:overview.fresher_jobs,note:`${pct(overview.fresher_percentage)} of selected postings`,Icon:GraduationCap,key:"fresher_jobs" as const},
                    {label:"Company labels",value:overview.company_labels,note:"Recorded employers",Icon:Building2,key:"company_labels" as const},
                    {label:"Location labels",value:overview.locations,note:"Includes non-city labels",Icon:MapPin,key:"locations" as const},
                ].map(({label,value,note,Icon,key},i)=><article className={`dash-kpi ${i===0?"dash-kpi-featured":""}`} key={key}><div className="kpi-label"><span>{label}</span><Icon size={16}/></div><div className="kpi-main"><strong>{num(value)}</strong><MiniBars label={`${label} by role (not a time trend)`} items={data.roles.roles.map(r=>({name:r.role_name,value:r[key]}))}/></div><small>{note}</small></article>)}
            </div>
            <div className="dash-grid">
                <Panel title="Role analysis" to="/roles" detail={`${data.roles.total_roles} role categories`} className="dash-role-panel"><RoleCarousel key={JSON.stringify(params)} roles={data.roles.roles}/></Panel>
                <Panel title="Salary benchmarks" to="/salary"><SalaryChart data={salaryData} overview={overview} loading={!salaryData && salaryQuery.isPending} failed={!salaryData && salaryQuery.isError} retry={()=>void salaryQuery.refetch()}/></Panel>
                <Panel title="Fresher opportunities" to="/roles"><FresherGauge data={overview}/></Panel>
                <Panel title="Top skills" to="/skills" detail={`${num(data.skills.unique_skills)} recorded skill labels`}>
                    {skills.length ? <div className="skill-rank-list">{skills.map(s=><div key={s.skill_id} className="skill-rank-row" tabIndex={0} data-readout={`${s.skill_name} · ${pct(s.demand_percentage)} of postings`}><span>{s.skill_name}</span><div className="lollipop-track"><i style={{width:`${s.jobs_requiring_skill/maxSkill*100}%`}}/></div><strong>{num(s.jobs_requiring_skill)}</strong></div>)}</div> : <div className="dash-empty">No skills found.</div>}
                    <p className="dash-note">Postings can contain multiple skills.</p>
                </Panel>
                <Panel title="Location demand" to="/locations" detail="Leading recorded location labels">
                    {cities.length ? <div className="city-list">{cities.map(c=><div key={c.location_id} className="city-row" tabIndex={0} data-readout={`${c.city_name} · ${num(c.fresher_jobs)} fresher jobs · ${pct(c.total_jobs ? 100*c.fresher_jobs/c.total_jobs : null)}`}><div><span>{c.city_name}</span><strong>{num(c.total_jobs)}</strong></div><div className="city-track"><span style={{width:`${c.total_jobs/maxCity*100}%`}}><i style={{width:`${c.total_jobs?c.fresher_jobs/c.total_jobs*100:0}%`}}/></span></div></div>)}</div> : <div className="dash-empty">No recorded locations.</div>}
                    <p className="dash-note city-legend"><i/> Fresher portion · Excludes the Remote label</p>
                </Panel>
                <Panel title="Work modes" to="/jobs" detail="Distribution across selected postings"><WorkModes data={overview}/></Panel>
            </div>
            <footer className="dash-footnote">Dataset snapshot: 10 June 2025. Historical job postings, not live vacancies or time trends. KPI mini charts compare role categories.</footer>
        </>}
    </div>;
}
