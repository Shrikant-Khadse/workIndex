import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatPercent, formatSalary } from "../utils/formatters";
import type { CompanyOverviewResponse, CompanyProfileResponse, CompanySort } from "../types/company";

function CompanyProfile({company, minSamples, onClose}: {
    company: {id: number; name: string};
    minSamples: number;
    onClose: () => void;
}) {
    const {params} = useJobFilters();
    const [topN,setTopN] = useState(5);
    const profileRef = useRef<HTMLDivElement>(null);
    useEffect(() => {
        profileRef.current?.scrollIntoView({block:"start",behavior:"auto"});
        profileRef.current?.focus({preventScroll:true});
    },[company.id]);

    const query = useQuery({
        queryKey:["company-profile",params,company.id,minSamples,topN],
        queryFn:({signal}) => apiGet<CompanyProfileResponse>("/companies/profile",{
            ...params,company_id:company.id,min_salary_samples:minSamples,top_n:topN,
        },signal),
    });
    const profile = query.data;

    return (
        <div ref={profileRef} tabIndex={-1} className="analytics-page" aria-label={`Company profile: ${company.name}`}>
            <AnalyticsPanel title={profile?.company_name ?? company.name} detail="Company profile within the applied global filters." action={<div className="analytics-toolbar">
                <button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching} onClick={()=>void query.refetch()}>Refresh profile</button>
                <button type="button" className="ui-button ui-button-secondary" onClick={onClose}><X size={15}/> Close profile</button>
            </div>}>
                <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={()=>void query.refetch()}/>
                {profile && (
                    <>
                        <AnalyticsMetrics items={[
                            {label:"Company postings",value:formatCount(profile.total_jobs)},
                            {label:"Fresher opportunities",value:formatCount(profile.fresher_jobs),note:formatPercent(profile.fresher_percentage)},
                            {label:"Median salary",value:formatSalary(profile.median_salary_lpa),note:`${formatCount(profile.valid_salary_jobs)} valid salary records`},
                            {label:"Skill coverage",value:formatPercent(profile.skill_coverage_percentage),note:`${formatCount(profile.jobs_with_recorded_skills)} jobs with skills`},
                        ]}/>
                        <div className="analytics-row-stats" style={{marginTop:14}}>
                            <span>{formatCount(profile.role_categories)} role categories</span>
                            <span>{formatCount(profile.locations)} location labels</span>
                            <span>{formatCount(profile.early_career_jobs)} early-career jobs</span>
                            <span>{formatCount(profile.unique_skill_labels)} skill labels</span>
                        </div>
                        <div className="analytics-grid-two">
                            <div>
                                <div className="analytics-detail-row"><span>Average salary</span><strong>{formatSalary(profile.average_salary_lpa)}</strong></div>
                                <div className="analytics-detail-row"><span>Salary coverage</span><strong>{formatPercent(profile.salary_coverage_percentage)}</strong></div>
                                <div className="analytics-detail-row"><span>Minimum salary sample</span><strong>{profile.meets_minimum_salary_sample ? "Met" : "Not met"} ({profile.min_salary_samples})</strong></div>
                            </div>
                            <div>
                                <div className="analytics-detail-row"><span>On-site postings</span><strong>{formatCount(profile.onsite_jobs)}</strong></div>
                                <div className="analytics-detail-row"><span>Remote postings</span><strong>{formatCount(profile.remote_jobs)}</strong></div>
                                <div className="analytics-detail-row"><span>Hybrid postings</span><strong>{formatCount(profile.hybrid_jobs)}</strong></div>
                            </div>
                        </div>
                    </>
                )}
            </AnalyticsPanel>
            {profile && (
                <>
                    <div className="analytics-grid-two">
                        <AnalyticsPanel title="Role distribution">
                            <AnalyticsTable headers={["Role","Postings","Fresher","Share"]} empty={!profile.roles.length}>
                                {profile.roles.map(item=><tr key={item.role_id}><th scope="row">{item.role_name}</th><td>{formatCount(item.job_count)}</td><td>{formatCount(item.fresher_jobs)}</td><td>{formatPercent(item.share_percentage)}</td></tr>)}
                            </AnalyticsTable>
                        </AnalyticsPanel>
                        <AnalyticsPanel title="Location distribution">
                            <AnalyticsTable headers={["Location","Postings","Fresher","Share"]} empty={!profile.location_items.length}>
                                {profile.location_items.map(item=><tr key={`${item.location_id ?? "unknown"}-${item.city_name}`}><th scope="row">{item.city_name}</th><td>{formatCount(item.job_count)}</td><td>{formatCount(item.fresher_jobs)}</td><td>{formatPercent(item.share_percentage)}</td></tr>)}
                            </AnalyticsTable>
                        </AnalyticsPanel>
                    </div>
                    <AnalyticsPanel title="Skills demanded by this company" action={<label className="analytics-control"><span>Top skills</span><select value={topN} onChange={event=>setTopN(Number(event.target.value))}>{[5,10,15,25].map(n=><option value={n} key={n}>{n}</option>)}</select></label>}>
                        <AnalyticsTable headers={["Rank","Skill","Postings","Fresher postings","Demand"]} empty={!profile.skills.length}>
                            {profile.skills.map(skill=><tr key={skill.skill_id}><td>{skill.skill_rank}</td><th scope="row">{skill.skill_name}</th><td>{formatCount(skill.jobs_requiring_skill)}</td><td>{formatCount(skill.fresher_jobs)}</td><td>{formatPercent(skill.demand_percentage)}</td></tr>)}
                        </AnalyticsTable>
                    </AnalyticsPanel>
                    <p className="analytics-note">Profiles represent recorded company labels in the historical dataset, not verified corporate headcounts or live hiring status.</p>
                </>
            )}
        </div>
    );
}

function CompanyResults() {
    const {params} = useJobFilters();
    const [draftSearch,setDraftSearch] = useState("");
    const [search,setSearch] = useState("");
    const [sortBy,setSortBy] = useState<CompanySort>("demand");
    const [minJobs,setMinJobs] = useState(1);
    const [minSamples,setMinSamples] = useState(10);
    const [page,setPage] = useState(1);
    const [pageSize,setPageSize] = useState(25);
    const [selected,setSelected] = useState<{id:number;name:string} | null>(null);

    const query = useQuery({
        queryKey:["company-intelligence",params,search,sortBy,minJobs,minSamples,page,pageSize],
        queryFn:({signal})=>apiGet<CompanyOverviewResponse>("/companies/overview",{
            ...params,search,sort_by:sortBy,min_jobs:minJobs,min_salary_samples:minSamples,page,page_size:pageSize,
        },signal),
    });
    const data = query.data;

    function searchCompanies(event:FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setSearch(draftSearch.trim());
        setPage(1);
        setSelected(null);
    }

    function clearSearch() {
        setDraftSearch("");
        setSearch("");
        setPage(1);
        setSelected(null);
    }

    return (
        <>
            <AnalyticsPanel title="Company ranking" detail="Search recorded employer names and refine the ranking. All global filters remain active." action={<button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching} onClick={()=>void query.refetch()}>Refresh ranking</button>}>
                <form className="analytics-toolbar" onSubmit={searchCompanies}>
                    <label className="analytics-control"><span>Company name</span><input type="search" maxLength={150} value={draftSearch} placeholder="Search employer…" onChange={event=>setDraftSearch(event.target.value)}/></label>
                    <button type="submit" className="ui-button ui-button-primary">Search</button>
                    <button type="button" className="ui-button ui-button-secondary" disabled={!draftSearch && !search} onClick={clearSearch}>Clear</button>
                </form>
                <div className="analytics-toolbar">
                    <label className="analytics-control"><span>Rank by</span><select value={sortBy} onChange={event=>{setSortBy(event.target.value as CompanySort);setPage(1);}}><option value="demand">Total job demand</option><option value="fresher_jobs">Fresher job count</option><option value="fresher_percentage">Fresher share</option><option value="average_salary">Average salary</option><option value="median_salary">Median salary</option><option value="salary_coverage">Salary coverage</option></select></label>
                    <label className="analytics-control"><span>Minimum jobs</span><select value={minJobs} onChange={event=>{setMinJobs(Number(event.target.value));setPage(1);}}>{[1,5,10,25,50,100,250,500].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                    <label className="analytics-control"><span>Minimum salary samples</span><select value={minSamples} onChange={event=>{setMinSamples(Number(event.target.value));setPage(1);}}>{[1,5,10,25,30,50,100].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                    <label className="analytics-control"><span>Rows per page</span><select value={pageSize} onChange={event=>{setPageSize(Number(event.target.value));setPage(1);}}>{[10,25,50,100].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                </div>
            </AnalyticsPanel>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={()=>void query.refetch()}/>
            {data && <>
                <AnalyticsMetrics items={[
                    {label:"Selected postings",value:formatCount(data.total_jobs),note:`${formatCount(data.total_fresher_jobs)} fresher jobs`},
                    {label:"Company labels",value:formatCount(data.total_company_labels)},
                    {label:"Qualifying company labels",value:formatCount(data.qualifying_company_labels)},
                    {label:"Qualifying postings",value:formatCount(data.qualifying_jobs)},
                ]}/>
                {selected && <CompanyProfile key={selected.id} company={selected} minSamples={minSamples} onClose={()=>setSelected(null)}/>}
                <AnalyticsPanel title="Employer directory" detail={search ? `Results for “${search}”` : "Ranked recorded company labels"}>
                    <AnalyticsTable headers={["Rank","Company","Jobs","Fresher jobs","Fresher share","Role categories","Locations","Salary samples","Median salary","Coverage","Profile"]} empty={!data.companies.length}>
                        {data.companies.map(item=><tr key={item.company_id}><td>{item.company_rank}</td><th scope="row">{item.company_name}</th><td>{formatCount(item.total_jobs)}</td><td>{formatCount(item.fresher_jobs)}</td><td>{formatPercent(item.fresher_percentage)}</td><td>{item.role_categories}</td><td>{item.locations}</td><td>{formatCount(item.valid_salary_jobs)}</td><td>{formatSalary(item.median_salary_lpa)}</td><td>{formatPercent(item.salary_coverage_percentage)}</td><td><button type="button" className="ui-button ui-button-secondary" onClick={()=>setSelected({id:item.company_id,name:item.company_name})} aria-label={`View profile: ${item.company_name}`}>View</button></td></tr>)}
                    </AnalyticsTable>
                    <div className="analytics-toolbar" style={{justifyContent:"space-between",marginTop:14}}>
                        <span className="analytics-note" role="status">{data.total_pages ? `Page ${data.page} of ${data.total_pages}` : "No pages"} · {formatCount(data.qualifying_company_labels)} matching labels</span>
                        <div style={{display:"flex",gap:8,flexWrap:"wrap"}}>
                            <button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching || page <= 1} onClick={()=>setPage(previous=>Math.max(1,previous-1))}><ChevronLeft size={15}/>Previous</button>
                            <button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching || !data.has_more} onClick={()=>setPage(previous=>previous+1)}>Next<ChevronRight size={15}/></button>
                        </div>
                    </div>
                    <p className="analytics-note">A company label can represent an employer, staffing agency or generic listing name. Salary benchmarks require the chosen minimum number of valid records.</p>
                </AnalyticsPanel>
            </>}
        </>
    );
}

export default function CompanyIntelligencePage() {
    const {params} = useJobFilters();
    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Company profiles" description="Explore employer demand, hiring patterns, salary coverage and company-specific skill requirements."/>
            <GlobalFilters/>
            <CompanyResults key={JSON.stringify(params)}/>
        </div>
    );
}
