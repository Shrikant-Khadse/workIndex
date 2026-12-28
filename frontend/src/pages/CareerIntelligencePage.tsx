import { useRef, useState } from "react";
import type { FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Plus, X } from "lucide-react";

import { apiGet, apiPost } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatDecimal, formatPercent, formatSalary } from "../utils/formatters";
import type { SearchOptions } from "../types/filters";
import type { CareerMatchRequest, SkillGapRequest, CareerSkillItem, CareerMatchResponse, CareerMatchItem, SkillGapResponse, SkillGapSort } from "../types/career";

const MAX_SKILLS = 50;
const PAGE_SIZE = 10;

function SkillPicker({selected, onAdd, onRemove, onClear}: {
    selected: CareerSkillItem[];
    onAdd: (skill: CareerSkillItem) => void;
    onRemove: (id: number) => void;
    onClear: () => void;
}) {
    const [draft,setDraft] = useState("");
    const [search,setSearch] = useState("");
    const [offset,setOffset] = useState(0);
    const selectedIds = new Set(selected.map(skill=>skill.skill_id));
    const query = useQuery({
        queryKey:["career-skill-picker",search,offset],
        queryFn:({signal})=>apiGet<SearchOptions>("/filters/skills",{search,limit:PAGE_SIZE,offset},signal),
    });
    function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setSearch(draft.trim());
        setOffset(0);
    }
    const items = query.data?.items ?? [];
    return (
        <AnalyticsPanel title="Your skills" detail="Select the recorded skill labels you know. Market filters define the target jobs; this list defines your own skills." action={<button className="ui-button ui-button-secondary" type="button" disabled={!selected.length} onClick={onClear}>Clear skills</button>}>
            <div className="analytics-row-stats" aria-live="polite"><span>{selected.length} / {MAX_SKILLS} skills selected</span></div>
            {selected.length === 0 ? <p className="analytics-note">Choose at least one skill to start the analysis.</p> : (
                <div style={{display:"flex",gap:8,flexWrap:"wrap",marginBottom:16}}>
                    {selected.map(skill=><button key={skill.skill_id} type="button" className="ui-button ui-button-secondary" onClick={()=>onRemove(skill.skill_id)} aria-label={`Remove ${skill.skill_name}`}>{skill.skill_name}<X size={14}/></button>)}
                </div>
            )}
            <form className="analytics-toolbar" onSubmit={submit}>
                <label className="analytics-control" style={{flex:"1 1 210px"}}><span>Search skills</span><input type="search" value={draft} maxLength={100} placeholder="e.g. Python, SQL, Excel" onChange={event=>setDraft(event.target.value)}/></label>
                <button type="submit" className="ui-button ui-button-primary">Search</button>
                <button type="button" className="ui-button ui-button-secondary" disabled={!draft && !search} onClick={()=>{setDraft("");setSearch("");setOffset(0);}}>Reset search</button>
            </form>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={()=>void query.refetch()}/>
            {query.data && <>
                {items.length ? <div className="career-skill-grid" aria-label="Available skills">
                    {items.map(item=>{
                        const added=selectedIds.has(item.value);
                        return <button key={item.value} type="button" className={`career-skill-option ${added?"chosen":""}`} disabled={added || selected.length>=MAX_SKILLS} onClick={()=>onAdd({skill_id:item.value,skill_name:item.label})} aria-label={added ? `${item.label} selected` : `Add ${item.label}`}>
                            <span><strong>{item.label}</strong><small>{formatCount(item.job_count)} postings</small></span><span>{added ? "Selected" : <Plus size={16}/>}</span>
                        </button>;
                    })}
                </div> : <p className="analytics-empty">No skill labels found. Try another search.</p>}
                <div className="analytics-toolbar" style={{justifyContent:"space-between",marginTop:12}}>
                    <span className="analytics-note" role="status">{items.length ? `Showing ${offset+1}–${offset+items.length}` : "No results"}{search ? ` for “${search}”` : ""}</span>
                    <div style={{display:"flex",gap:8}}>
                        <button type="button" className="ui-button ui-button-secondary" disabled={offset===0 || query.isFetching} onClick={()=>setOffset(value=>Math.max(0,value-PAGE_SIZE))}><ChevronLeft size={15}/>Previous</button>
                        <button type="button" className="ui-button ui-button-secondary" disabled={!query.data.has_more || query.isFetching} onClick={()=>setOffset(value=>value+PAGE_SIZE)}>Next<ChevronRight size={15}/></button>
                    </div>
                </div>
            </>}
        </AnalyticsPanel>
    );
}

function SkillLabels({skills, emptyText}: {skills: CareerSkillItem[]; emptyText: string}) {
    return skills.length ? <div className="analytics-row-stats" style={{marginBottom:0}}>{skills.map(skill=><span key={skill.skill_id}>{skill.skill_name}</span>)}</div> : <p className="analytics-note">{emptyText}</p>;
}

function MatchedJob({job}: {job: CareerMatchItem}) {
    return (
        <details className="premium-card" style={{padding:14,borderRadius:"var(--radius-sm)"}}>
            <summary style={{cursor:"pointer",fontSize:14}}>
                <strong>{job.match_rank}. {job.job_title}</strong>{" — "}{formatPercent(job.match_percentage)}
                <span className="analytics-note" style={{display:"block",marginLeft:16}}>{job.company_name} · {job.role_name} · {job.city_name} · {job.work_mode ?? "Work mode not recorded"}</span>
            </summary>
            <div className="analytics-track" aria-hidden="true" style={{marginTop:12}}><span style={{width:`${Math.max(0,Math.min(100,job.match_percentage))}%`}}/></div>
            <div className="analytics-row-stats" style={{marginTop:12}}>
                <span>{job.matched_skill_count} of {job.recorded_skill_count} recorded skills matched</span>
                <span>{job.missing_skill_count} missing</span>
                <span>{job.is_fresher_friendly === true ? "Fresher-friendly" : job.is_fresher_friendly === false ? "Not marked fresher-friendly" : "Eligibility not recorded"}</span>
                <span>{job.salary_midpoint_lpa === null ? "Salary unavailable" : `Salary midpoint: ${formatSalary(job.salary_midpoint_lpa)}`}</span>
            </div>
            <div className="analytics-grid-two">
                <div><h3 style={{fontSize:13,marginBottom:8}}>Matched skills</h3><SkillLabels skills={job.matched_skills} emptyText="No recorded matches."/></div>
                <div><h3 style={{fontSize:13,marginBottom:8}}>Missing skills</h3><SkillLabels skills={job.missing_skills} emptyText="All recorded skills matched."/></div>
            </div>
            <div style={{marginTop:12}}>
                <Link to={`/jobs?job_id=${job.job_id}`} className="ui-button ui-button-secondary" target="_blank" rel="noopener noreferrer">View full job details (new tab)</Link>
            </div>
        </details>
    );
}

function MatchResults({data}: {data: CareerMatchResponse}) {
    return <>
        <AnalyticsMetrics items={[
            {label:"Selected postings",value:formatCount(data.total_jobs),note:`${formatCount(data.jobs_with_recorded_skills)} with recorded skills`},
            {label:"Jobs meeting target",value:formatCount(data.qualifying_jobs),note:`At least ${formatPercent(data.min_match_percentage)} recorded skill match`},
            {label:"Average match",value:formatPercent(data.average_match_percentage),note:"Across jobs with recorded skills"},
            {label:"Full skill matches",value:formatCount(data.full_match_jobs),note:"All recorded skills matched"},
        ]}/>
        <AnalyticsPanel title="Skill match distribution" detail="Recorded skills matched per posting, not an assessment of every hiring requirement.">
            <div className="analytics-row-stats">
                <span>{formatCount(data.jobs_with_any_match)} jobs with at least one match</span>
                <span>{formatCount(data.jobs_without_recorded_skills)} jobs with no recorded skills</span>
            </div>
            <div className="analytics-bars">
                {data.match_distribution.map((band,index)=><div className="analytics-bar-item" key={`${band.label}-${index}`}><div><span>{band.label}</span><strong>{formatCount(band.job_count)}</strong></div><div className="analytics-track"><span style={{width:`${data.total_jobs ? Math.min(100,100*band.job_count/data.total_jobs) : 0}%`}}/></div></div>)}
            </div>
        </AnalyticsPanel>
        <AnalyticsPanel title="Matching job postings" detail={`Showing ${formatCount(data.matches.length)} of ${formatCount(data.qualifying_jobs)} qualifying historical postings. Expand a job to inspect its skills.`}>
            {!data.matches.length ? <p className="analytics-empty">No postings meet the selected match threshold. Try more skills, a lower threshold or broader market filters.</p> : <div style={{display:"grid",gap:10}}>{data.matches.map(job=><MatchedJob key={job.job_id} job={job}/>)}</div>}
        </AnalyticsPanel>
    </>;
}

function GapResults({data,onAdd,atLimit}: {data: SkillGapResponse; onAdd:(skill:CareerSkillItem)=>void; atLimit:boolean}) {
    return <>
        <AnalyticsMetrics items={[
            {label:"Current qualifying jobs",value:formatCount(data.current_qualifying_jobs)},
            {label:"Current average match",value:formatPercent(data.current_average_match_percentage)},
            {label:"Candidate missing skills",value:formatCount(data.qualifying_skill_labels),note:`At least ${formatCount(data.min_skill_jobs)} postings per skill`},
            {label:"Target match",value:formatPercent(data.target_match_percentage)},
        ]}/>
        <AnalyticsPanel title="Recommended skills to learn" detail="Each row simulates adding one skill independently to your current selection. Gains must not be added together.">
            <AnalyticsTable headers={["Priority","Skill","Demand","Newly meeting target","Potential qualifying jobs","Avg. gain (pp)","Potential avg. match","Simulate"]} empty={!data.recommendations.length} emptyText="No additional skills meet the selected criteria.">
                {data.recommendations.map(item=><tr key={item.skill_id}>
                    <td>{item.priority_rank}</td><th scope="row">{item.skill_name}</th>
                    <td>{formatCount(item.jobs_requiring_skill)} ({formatPercent(item.demand_percentage)})</td>
                    <td>{formatCount(item.newly_reaching_threshold_jobs)}</td><td>{formatCount(item.potential_qualifying_jobs)}</td>
                    <td>+{formatDecimal(item.potential_average_gain_pp)}</td><td>{formatPercent(item.potential_average_match_percentage)}</td>
                    <td><button type="button" disabled={atLimit} className="ui-button ui-button-secondary" onClick={()=>onAdd({skill_id:item.skill_id,skill_name:item.skill_name})}><Plus size={14}/>Try skill</button></td>
                </tr>)}
            </AnalyticsTable>
            <p className="analytics-note">“Try skill” adds it to your scenario, not to a verified qualification. Run the analysis again to calculate its combined effect with the other selected skills. pp = percentage points.</p>
        </AnalyticsPanel>
    </>;
}

interface AnalysisRun {
    signature: string;
    number: number;
    match: CareerMatchRequest;
    gap: SkillGapRequest;
}

function CareerResults({run,onAdd,atLimit}: {run:AnalysisRun;onAdd:(skill:CareerSkillItem)=>void;atLimit:boolean}) {
    const match = useQuery({
        queryKey:["career-match",run.match,run.number],
        queryFn:({signal})=>apiPost<CareerMatchResponse>("/career/match",run.match,signal),
        staleTime:0,
        retry:false,
    });
    const gap = useQuery({
        queryKey:["career-gap",run.gap,run.number],
        queryFn:({signal})=>apiPost<SkillGapResponse>("/career/skill-gap",run.gap,signal),
        staleTime:0,
        retry:false,
    });
    return <>
        <div className="analytics-toolbar" style={{justifyContent:"space-between",alignItems:"center"}}>
            <h2 style={{fontFamily:"var(--font-heading)",fontSize:24}}>Career match</h2>
            <button type="button" className="ui-button ui-button-secondary" disabled={match.isFetching} onClick={()=>void match.refetch()}>Refresh matches</button>
        </div>
        <AnalyticsStatus pending={match.isPending} error={match.error} onRetry={()=>void match.refetch()}/>
        {match.data && !match.isError && <MatchResults data={match.data}/>}
        <div className="analytics-toolbar" style={{justifyContent:"space-between",alignItems:"center"}}>
            <h2 style={{fontFamily:"var(--font-heading)",fontSize:24}}>Skill gap analysis</h2>
            <button type="button" className="ui-button ui-button-secondary" disabled={gap.isFetching} onClick={()=>void gap.refetch()}>Refresh skill gaps</button>
        </div>
        <AnalyticsStatus pending={gap.isPending} error={gap.error} onRetry={()=>void gap.refetch()}/>
        {gap.data && !gap.isError && <GapResults data={gap.data} onAdd={onAdd} atLimit={atLimit}/>}
    </>;
}

export default function CareerIntelligencePage() {
    const {filters} = useJobFilters();
    const [selected,setSelected] = useState<CareerSkillItem[]>([]);
    const [threshold,setThreshold] = useState(25);
    const [matchTopN,setMatchTopN] = useState(25);
    const [gapTopN,setGapTopN] = useState(10);
    const [minSkillJobs,setMinSkillJobs] = useState(5);
    const [sortBy,setSortBy] = useState<SkillGapSort>("threshold_gain");
    const [run,setRun] = useState<AnalysisRun|null>(null);
    const resultsRef = useRef<HTMLDivElement>(null);
    const settingsRef = useRef<HTMLDivElement>(null);

    const match:CareerMatchRequest = {
        role_id:filters.role_id, location_id:filters.location_id,
        company_id:filters.company?.value ?? null, skill_id:filters.skill?.value ?? null,
        career_stage:filters.career_stage, work_mode:filters.work_mode || null,
        min_salary_lpa:filters.min_salary_lpa,max_salary_lpa:filters.max_salary_lpa,
        selected_skill_ids:selected.map(skill=>skill.skill_id).sort((a,b)=>a-b),
        min_match_percentage:threshold,top_n:matchTopN,
    };
    const gap:SkillGapRequest = {...match,top_n:gapTopN,min_skill_jobs:minSkillJobs,sort_by:sortBy};
    const signature = JSON.stringify({match,gap});
    const current = run !== null && run.signature === signature;

    function addSkill(skill:CareerSkillItem) {
        setSelected(old=>old.length>=MAX_SKILLS || old.some(item=>item.skill_id===skill.skill_id) ? old : [...old,skill]);
    }

    function analyze(event:FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if(!selected.length || !Number.isFinite(threshold) || threshold<1 || threshold>100) return;
        setRun(old=>({signature,number:(old?.number ?? 0)+1,match,gap}));
        requestAnimationFrame(()=>resultsRef.current?.scrollIntoView({block:"start",behavior:"instant"}));
    }

    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Career explorer" description="Match your skills to historical job postings and explore which additional skills could improve recorded skill coverage."/>
            <GlobalFilters/>
            <div className="career-config-grid">
            <SkillPicker selected={selected} onAdd={addSkill} onRemove={id=>setSelected(old=>old.filter(skill=>skill.skill_id!==id))} onClear={()=>setSelected([])}/>
            <div ref={settingsRef}><AnalyticsPanel title="Analysis settings" detail="The target is a percentage of each posting's recorded skills, not a probability of being hired.">
                <form onSubmit={analyze}>
                    <div className="analytics-toolbar career-settings">
                        <label className="analytics-control"><span>Minimum match (%)</span><input type="number" min={1} max={100} step={1} required value={Number.isNaN(threshold) ? "" : threshold} onChange={event=>setThreshold(event.target.valueAsNumber)}/></label>
                        <label className="analytics-control"><span>Matching jobs returned</span><select value={matchTopN} onChange={event=>setMatchTopN(Number(event.target.value))}>{[10,25,50,100].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                        <label className="analytics-control"><span>Recommended skills</span><select value={gapTopN} onChange={event=>setGapTopN(Number(event.target.value))}>{[5,10,20,50,100].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                        <label className="analytics-control"><span>Minimum demand per skill</span><select value={minSkillJobs} onChange={event=>setMinSkillJobs(Number(event.target.value))}>{[1,5,10,25,50,100].map(n=><option value={n} key={n}>{n} jobs</option>)}</select></label>
                        <label className="analytics-control"><span>Recommendation ranking</span><select value={sortBy} onChange={event=>setSortBy(event.target.value as SkillGapSort)}><option value="threshold_gain">New jobs meeting target</option><option value="match_gain">Average match gain</option><option value="demand">Skill demand</option></select></label>
                    </div>
                    <div className="analytics-toolbar" style={{marginTop:12}}>
                        <button type="submit" className="ui-button ui-button-primary" disabled={!selected.length || !Number.isFinite(threshold) || threshold<1 || threshold>100}>Analyze career fit</button>
                        <button type="button" className="ui-button ui-button-secondary" disabled={!run} onClick={()=>setRun(null)}>Clear analysis</button>
                    </div>
                    {!current && run && <p className="analytics-note" role="status">Your applied filters or analysis settings changed. Run the analysis again for updated results.</p>}
                </form>
            </AnalyticsPanel>
            </div></div>
            <div ref={resultsRef} className="career-results">{current && run && <CareerResults key={run.number} run={run} onAdd={skill=>{addSkill(skill);requestAnimationFrame(()=>settingsRef.current?.scrollIntoView({block:"start",behavior:"instant"}));}} atLimit={selected.length>=MAX_SKILLS}/>}</div>
            <p className="analytics-note">Source: 10 June 2025 dataset snapshot. Matches only compare recorded skill labels; experience, qualifications, missing data and other hiring requirements may affect suitability.</p>
        </div>
    );
}
