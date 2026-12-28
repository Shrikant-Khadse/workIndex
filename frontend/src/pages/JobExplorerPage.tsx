import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, ExternalLink, Search } from "lucide-react";

import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatSalary } from "../utils/formatters";
import type { JobDetailResponse, JobExplorerResponse, JobListItem, JobSort } from "../types/jobs";

function experienceLabel(job: JobListItem): string {
    if (!job.experience_known) return "Not recorded";
    const min = job.experience_min_yrs;
    const max = job.experience_max_yrs;
    if (min !== null && max !== null) return min === max ? `${min} yrs` : `${min}–${max} yrs`;
    if (min !== null) return `${min}+ yrs`;
    if (max !== null) return `Up to ${max} yrs`;
    return "Not recorded";
}

function eligibilityLabel(job: JobListItem): string {
    if (job.is_fresher_friendly === true) return "Fresher-friendly";
    if (job.is_early_career === true) return "Early career";
    if (!job.experience_known) return "Experience unknown";
    return "Not marked fresher / early career";
}

function salaryRange(job: JobListItem): string {
    if (!job.salary_valid) return job.salary_status || "No valid annual salary";
    const {salary_min_lpa:min,salary_max_lpa:max} = job;
    if (min === null || max === null) return formatSalary(job.salary_midpoint_lpa);
    if (min === max) return formatSalary(min);
    return `₹${min.toLocaleString("en-IN",{maximumFractionDigits:2})}–${max.toLocaleString("en-IN",{maximumFractionDigits:2})} LPA`;
}

function safePostingUrl(value: string | null): string | null {
    if (!value?.trim()) return null;
    try {
        const url = new URL(value);
        if ((url.protocol !== "https:" && url.protocol !== "http:") || url.username || url.password) return null;
        return url.href;
    } catch {
        return null;
    }
}

function DetailRow({label,value}: {label:string;value:string}) {
    return <div className="analytics-detail-row"><span>{label}</span><strong style={{textAlign:"right",overflowWrap:"anywhere",minWidth:0}}>{value}</strong></div>;
}

function JobDetails({jobId,onBack}: {jobId:number;onBack:()=>void}) {
    const focusRef=useRef<HTMLDivElement>(null);
    useEffect(()=>{
        focusRef.current?.scrollIntoView({block:"start",behavior:"auto"});
        focusRef.current?.focus({preventScroll:true});
    },[jobId]);

    const query=useQuery({
        queryKey:["job-detail",jobId],
        queryFn:({signal})=>apiGet<JobDetailResponse>(`/jobs/${jobId}`,{},signal),
        retry:false,
    });
    const job=query.data;
    const url=safePostingUrl(job?.job_url ?? null);

    return <div className="analytics-page" ref={focusRef} tabIndex={-1} aria-label="Job posting details">
        <AnalyticsHeading title={job?.job_title ?? "Job details"} description={job ? `${job.company_name} · ${job.city_name} · ${job.role_name}` : `Recorded posting #${jobId}`} refreshing={query.isFetching} onRefresh={()=>void query.refetch()}/>
        <div className="analytics-toolbar" style={{justifyContent:"space-between",alignItems:"center"}}>
            <button type="button" className="ui-button ui-button-secondary" onClick={onBack}><ChevronLeft size={16}/>Back to job explorer</button>
            {url && <a className="ui-button ui-button-secondary" href={url} target="_blank" rel="noopener noreferrer">Original posting <ExternalLink size={15}/></a>}
        </div>
        <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={()=>void query.refetch()}/>
        {job && !query.isError && <>
            <AnalyticsMetrics items={[
                {label:"Annual salary midpoint",value:job.salary_valid ? formatSalary(job.salary_midpoint_lpa) : "—",note:job.salary_valid ? "Advertised annual range midpoint" : job.salary_status ?? "No valid annual range"},
                {label:"Experience",value:experienceLabel(job),note:eligibilityLabel(job)},
                {label:"Recorded skills",value:formatCount(job.recorded_skill_count)},
                {label:"Work mode",value:job.work_mode ?? "Not recorded"},
            ]}/>
            <div className="analytics-grid-two">
                <AnalyticsPanel title="Posting details">
                    <DetailRow label="Job ID" value={String(job.job_id)}/>
                    <DetailRow label="Company label" value={job.company_name}/>
                    <DetailRow label="Role category" value={job.role_name}/>
                    <DetailRow label="Location label" value={job.city_name}/>
                    <DetailRow label="Experience classification" value={eligibilityLabel(job)}/>
                    <DetailRow label="Recorded experience text" value={job.experience_raw || "Not recorded"}/>
                    <DetailRow label="Date collected" value={job.scraped_at ?? "Not recorded"}/>
                    <DetailRow label="Original posted-date text" value={job.posted_date_raw || "Not recorded"}/>
                    <DetailRow label="Source" value={job.data_source || "Not recorded"}/>
                </AnalyticsPanel>
                <AnalyticsPanel title="Compensation and skills">
                    <DetailRow label="Validated annual salary range" value={job.salary_valid ? salaryRange(job) : "Unavailable"}/>
                    <DetailRow label="Salary status" value={job.salary_status || "Not recorded"}/>
                    <DetailRow label="Original salary text" value={job.salary_raw || "Not recorded"}/>
                    <h3 style={{fontSize:14,margin:"16px 0 10px"}}>Recorded skill requirements</h3>
                    {job.skills.length ? <div className="analytics-row-stats">{job.skills.map(skill=><span key={skill.skill_id}>{skill.skill_name}</span>)}</div> : <p className="analytics-note">No skill labels recorded for this posting.</p>}
                </AnalyticsPanel>
            </div>
            <AnalyticsPanel title="Job description" detail="Description as recorded in the dataset.">
                {job.job_description?.trim() ? <div style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere",lineHeight:1.7,fontSize:13}}>{job.job_description}</div> : <p className="analytics-empty">The original job description is not available in the dataset.</p>}
            </AnalyticsPanel>
            <p className="analytics-note">Historical posting collected {job.scraped_at || "in the dataset snapshot"}. The original listing may have expired, changed or been removed. It is not a verified live vacancy.</p>
        </>}
    </div>;
}

function JobDirectory({active,onOpen}: {active:boolean;onOpen:(id:number)=>void}) {
    const {params}=useJobFilters();
    const [draft,setDraft]=useState("");
    const [search,setSearch]=useState("");
    const [sortBy,setSortBy]=useState<JobSort>("job_id");
    const [salaryOnly,setSalaryOnly]=useState(false);
    const [page,setPage]=useState(1);
    const [pageSize,setPageSize]=useState(25);
    const top=useRef<HTMLDivElement>(null);
    const query=useQuery({
        queryKey:["job-explorer",params,search,sortBy,salaryOnly,page,pageSize],
        queryFn:({signal})=>apiGet<JobExplorerResponse>("/jobs",{
            ...params,search,sort_by:sortBy,valid_salary_only:salaryOnly,page,page_size:pageSize,
        },signal),
        enabled:active,
    });
    const data=query.data;

    function submit(event:FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setSearch(draft.trim());
        setPage(1);
    }
    function clearSearch() {
        setDraft("");
        setSearch("");
        setPage(1);
    }
    function goTo(next:number) {
        setPage(Math.max(1,Math.min(data?.total_pages || 1,next)));
        top.current?.scrollIntoView({block:"start",behavior:"auto"});
    }

    return <div hidden={!active}>
        <div className="analytics-page">
            <AnalyticsHeading title="Job explorer" description="Browse recorded tech job postings, compare requirements and inspect the original details." refreshing={query.isFetching} onRefresh={()=>void query.refetch()}/>
            <GlobalFilters/>
            <AnalyticsPanel title="Search jobs">
                <form onSubmit={submit} className="analytics-toolbar">
                    <label className="analytics-control" style={{flex:"1 1 240px"}}><span>Job title, company or keyword</span><input type="search" maxLength={150} placeholder="e.g. Data Analyst, Tata" value={draft} onChange={event=>setDraft(event.target.value)}/></label>
                    <button type="submit" className="ui-button ui-button-primary"><Search size={15}/>Search</button>
                    <button type="button" className="ui-button ui-button-secondary" disabled={!draft && !search} onClick={clearSearch}>Clear</button>
                </form>
                <div className="analytics-toolbar">
                    <label className="analytics-control"><span>Sort by</span><select value={sortBy} onChange={event=>{setSortBy(event.target.value as JobSort);setPage(1);}}><option value="job_id">Dataset order</option><option value="title">Job title (A–Z)</option><option value="salary_high">Highest salary midpoint</option><option value="salary_low">Lowest salary midpoint</option><option value="experience_low">Lowest required experience</option></select></label>
                    <label className="analytics-control"><span>Rows per page</span><select value={pageSize} onChange={event=>{setPageSize(Number(event.target.value));setPage(1);}}>{[10,25,50,100].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
                    <label style={{display:"flex",alignItems:"center",gap:8,minHeight:34,fontSize:12}}><input type="checkbox" checked={salaryOnly} onChange={event=>{setSalaryOnly(event.target.checked);setPage(1);}}/>Valid annual salary only</label>
                </div>
            </AnalyticsPanel>
            <AnalyticsStatus pending={query.isPending && active} error={query.error} onRetry={()=>void query.refetch()}/>
            {data && !query.isError && <>
                <AnalyticsMetrics items={[
                    {label:"Matching postings",value:formatCount(data.total_jobs),note:"Historical records"},
                    {label:"Fresher postings",value:formatCount(data.fresher_jobs),note:"Within selected results"},
                    {label:"Valid salary records",value:formatCount(data.valid_salary_jobs),note:"Within selected results"},
                    {label:"Result pages",value:formatCount(data.total_pages),note:`${data.page_size} results per page`},
                ]}/>
                <div ref={top}>
                    <AnalyticsPanel title="Job postings" detail={search ? `Results for “${search}”` : "Browse postings in the selected market scope."}>
                        <AnalyticsTable headers={["Job title / company","Location / work mode","Experience","Salary midpoint","Skills","Details"]} empty={!data.jobs.length}>
                            {data.jobs.map(job=><tr key={job.job_id}>
                                <th scope="row" style={{minWidth:180,maxWidth:360,whiteSpace:"normal"}}><strong style={{overflowWrap:"anywhere"}}>{job.job_title}</strong><p className="analytics-note">{job.company_name} · {job.role_name}</p></th>
                                <td style={{whiteSpace:"normal"}}>{job.city_name}<p className="analytics-note">{job.work_mode ?? "Not recorded"}</p></td>
                                <td>{experienceLabel(job)}<p className="analytics-note" style={{maxWidth:150,whiteSpace:"normal"}}>{eligibilityLabel(job)}</p></td>
                                <td>{job.salary_valid ? formatSalary(job.salary_midpoint_lpa) : "—"}{!job.salary_valid && <p className="analytics-note" style={{maxWidth:120,whiteSpace:"normal"}}>{job.salary_status ?? "Unavailable"}</p>}</td>
                                <td><strong>{job.recorded_skill_count}</strong><p className="analytics-note" style={{maxWidth:230,whiteSpace:"normal",overflowWrap:"anywhere"}}>{job.skills.slice(0,3).map(s=>s.skill_name).join(", ")}{job.recorded_skill_count>3 ? ", …" : ""}</p></td>
                                <td><button type="button" className="ui-button ui-button-secondary" onClick={()=>onOpen(job.job_id)} aria-label={`View details for ${job.job_title} at ${job.company_name}`}>View<ChevronRight size={15}/></button></td>
                            </tr>)}
                        </AnalyticsTable>
                        <div className="analytics-toolbar" style={{justifyContent:"space-between",marginTop:16,alignItems:"center"}}>
                            <span className="analytics-note" role="status">{data.jobs.length ? `Showing ${formatCount((data.page-1)*data.page_size+1)}–${formatCount((data.page-1)*data.page_size+data.jobs.length)} of ${formatCount(data.total_jobs)} postings` : "No matching postings"} · {data.total_pages ? `Page ${data.page} of ${data.total_pages}` : "No pages"}</span>
                            <div style={{display:"flex",gap:8,flexWrap:"wrap"}}>
                                <button type="button" className="ui-button ui-button-secondary" disabled={page<=1 || query.isFetching} onClick={()=>goTo(1)}>First</button>
                                <button type="button" className="ui-button ui-button-secondary" disabled={page<=1 || query.isFetching} onClick={()=>goTo(page-1)}><ChevronLeft size={15}/>Previous</button>
                                <button type="button" className="ui-button ui-button-secondary" disabled={!data.has_more || query.isFetching} onClick={()=>goTo(page+1)}>Next<ChevronRight size={15}/></button>
                                <button type="button" className="ui-button ui-button-secondary" disabled={page>=data.total_pages || query.isFetching} onClick={()=>goTo(data.total_pages)}>Last</button>
                            </div>
                        </div>
                    </AnalyticsPanel>
                </div>
            </>}
            <p className="analytics-note">Source: 10 June 2025 dataset snapshot. Job postings are historical records, not guaranteed active vacancies. Salary is an advertised midpoint, not an actual earnings figure.</p>
        </div>
    </div>;
}

export default function JobExplorerPage() {
    const {params}=useJobFilters();
    const [searchParams,setSearchParams]=useSearchParams();
    const rawId=searchParams.get("job_id");
    const number=rawId && /^[1-9]\d*$/.test(rawId) ? Number(rawId) : null;
    const jobId=number!==null && Number.isSafeInteger(number) ? number : null;
    const invalidId=rawId!==null && jobId===null;

    function close() {
        setSearchParams(previous=>{
            const next=new URLSearchParams(previous);
            next.delete("job_id");
            return next;
        });
    }
    function open(id:number) {
        setSearchParams(previous=>{
            const next=new URLSearchParams(previous);
            next.set("job_id",String(id));
            return next;
        });
    }

    return <div className="analytics-page">
        <JobDirectory key={JSON.stringify(params)} active={jobId===null && !invalidId} onOpen={open}/>
        {jobId!==null && <JobDetails key={jobId} jobId={jobId} onBack={close}/>}
        {invalidId && <AnalyticsPanel title="Invalid job ID"><p className="analytics-note">Choose a job from the directory to view its details.</p><button type="button" className="ui-button ui-button-secondary" onClick={close}>Back to job explorer</button></AnalyticsPanel>}
    </div>;
}
