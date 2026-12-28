import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatDecimal, formatPercent, formatSalary } from "../utils/formatters";
import type { SkillAnalyticsResponse } from "../types/market";

export default function SkillIntelligencePage() {
    const {params} = useJobFilters();
    const [topN,setTopN] = useState(25);
    const [search,setSearch] = useState("");
    const query = useQuery({
        queryKey:["skill-intelligence",params,topN],
        queryFn:({signal}) => apiGet<SkillAnalyticsResponse>("/skills/overview",{...params,top_n:topN},signal),
    });
    const data = query.data;
    const skills = data?.skills ?? [];
    const visibleRows = skills.filter(skill => skill.skill_name.toLowerCase().includes(search.trim().toLowerCase()));
    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Skill insights" description="Discover skills demanded within the selected job market." refreshing={query.isFetching} onRefresh={() => void query.refetch()}/>
            <GlobalFilters/>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={() => void query.refetch()}/>
            {data && <>
                <AnalyticsMetrics items={[
                    {label:"Job postings",value:formatCount(data.total_jobs)},
                    {label:"Unique skill labels",value:formatCount(data.unique_skills)},
                    {label:"Skill relationships",value:formatCount(data.skill_relationships)},
                    {label:"Skill coverage",value:formatPercent(data.skill_coverage_percentage),note:`${formatCount(data.jobs_with_skills)} jobs with skills`},
                ]}/>
                <div className="analytics-grid-two">
                    <AnalyticsPanel title="Leading skills" detail="Top 8 returned skills by posting demand.">
                        {skills.length ? <div className="analytics-lollipop-list">
                            {skills.slice(0,8).map(skill=><div key={skill.skill_id} className="analytics-lollipop-row"><span>{skill.skill_name}</span><div><i style={{width:`${100*skill.jobs_requiring_skill/Math.max(1,...skills.slice(0,8).map(s=>s.jobs_requiring_skill))}%`}}/></div><strong>{formatCount(skill.jobs_requiring_skill)}</strong></div>)}
                        </div> : <p className="analytics-empty">No matching skills.</p>}
                    </AnalyticsPanel>
                    <AnalyticsPanel title="Skill coverage">
                        <strong className="analytics-large-value">{formatPercent(data.skill_coverage_percentage)}</strong>
                        <p className="analytics-note">Share of selected postings with recorded skills.</p>
                        <div className="analytics-track analytics-coverage-track"><span style={{width:`${Math.max(0,Math.min(100,data.skill_coverage_percentage ?? 0))}%`}}/></div>
                        <div className="analytics-detail-row"><span>Jobs with recorded skills</span><strong>{formatCount(data.jobs_with_skills)}</strong></div>
                        <div className="analytics-detail-row"><span>Jobs without recorded skills</span><strong>{formatCount(Math.max(0,data.total_jobs-data.jobs_with_skills))}</strong></div>
                        <div className="analytics-detail-row"><span>Average skills per job with skills</span><strong>{formatDecimal(data.average_skills_per_job)}</strong></div>
                        <p className="analytics-note">A job may require multiple skills. Demand percentages are not additive.</p>
                    </AnalyticsPanel>
                </div>
                <AnalyticsPanel title="Skill demand explorer" detail={`${formatCount(visibleRows.length)} of ${formatCount(skills.length)} returned skills`} action={
                    <div className="analytics-toolbar"><label className="analytics-control"><span>Top results</span><select value={topN} onChange={event=>setTopN(Number(event.target.value))}>{[10,25,50,100].map(n=><option value={n} key={n}>{n}</option>)}</select></label><label className="analytics-control"><span>Search returned skills</span><input type="search" placeholder="Search…" value={search} onChange={event=>setSearch(event.target.value)}/></label></div>
                }>
                    <AnalyticsTable headers={["Rank","Skill","Jobs","Demand","Fresher jobs","Salary samples","Average salary","Salary coverage"]} empty={!visibleRows.length}>
                        {visibleRows.map(skill=><tr key={skill.skill_id}><td>{skill.skill_rank}</td><th scope="row">{skill.skill_name}</th><td>{formatCount(skill.jobs_requiring_skill)}</td><td>{formatPercent(skill.demand_percentage)}</td><td>{formatCount(skill.fresher_jobs)}</td><td>{formatCount(skill.valid_salary_jobs)}</td><td>{formatSalary(skill.average_salary_lpa)}</td><td>{formatPercent(skill.salary_coverage_percentage)}</td></tr>)}
                    </AnalyticsTable>
                </AnalyticsPanel>
            </>}
        </div>
    );
}
