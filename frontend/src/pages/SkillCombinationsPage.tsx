import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatDecimal, formatPercent, formatSalary } from "../utils/formatters";
import type { PairSort, RolePairResponse, SkillPairResponse } from "../types/market";

function OverallPairs() {
    const {params} = useJobFilters();
    const [sort,setSort] = useState<PairSort>("demand");
    const [topN,setTopN] = useState(25);
    const [minAssociation,setMinAssociation] = useState(30);
    const [minSalary,setMinSalary] = useState(30);
    const query = useQuery({
        queryKey:["skill-pairs",params,sort,topN,minAssociation,minSalary],
        queryFn:({signal}) => apiGet<SkillPairResponse>("/skills/pairs",{
            ...params,top_n:topN,sort_by:sort,
            min_association_jobs:minAssociation,min_salary_samples:minSalary,
        },signal),
    });
    const data = query.data;
    return (
        <>
            <AnalyticsPanel title="Pair ranking" detail="Association lift compares observed co-occurrence against independent occurrence." action={<button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>}>
                <div className="analytics-toolbar">
                    <label className="analytics-control"><span>Rank by</span><select value={sort} onChange={event=>setSort(event.target.value as PairSort)}><option value="demand">Posting demand</option><option value="lift">Association lift</option><option value="salary">Average salary</option></select></label>
                    <label className="analytics-control"><span>Top pairs</span><select value={topN} onChange={event=>setTopN(Number(event.target.value))}>{[10,25,50,100].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
                    {sort === "lift" && <label className="analytics-control"><span>Min. association jobs</span><select value={minAssociation} onChange={event=>setMinAssociation(Number(event.target.value))}>{[5,10,30,50,100].map(n=><option key={n} value={n}>{n}</option>)}</select></label>}
                    {sort === "salary" && <label className="analytics-control"><span>Min. salary samples</span><select value={minSalary} onChange={event=>setMinSalary(Number(event.target.value))}>{[5,10,30,50,100].map(n=><option key={n} value={n}>{n}</option>)}</select></label>}
                </div>
                <p className="analytics-note">Salary and association rankings depend on sample sizes. Association does not imply causation.</p>
            </AnalyticsPanel>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={() => void query.refetch()}/>
            {data && <>
                <AnalyticsMetrics items={[
                    {label:"Selected postings",value:formatCount(data.total_jobs)},
                    {label:"Postings with skills",value:formatCount(data.jobs_with_recorded_skills)},
                    {label:"Returned combinations",value:formatCount(data.items.length)},
                    {label:"Query source",value:data.source === "summary" ? "Summary" : "Dynamic",note:"Calculated from the database"},
                ]}/>
                <AnalyticsPanel title="Skill pairs" detail="Support is the share of selected postings that contain both skills.">
                    <AnalyticsTable headers={["Skill one","Skill two","Pair jobs","Support","Association lift","Salary samples","Average salary","Salary coverage"]} empty={!data.items.length}>
                        {data.items.map(pair=><tr key={`${pair.skill_one_id}-${pair.skill_two_id}`}><th scope="row">{pair.skill_one}</th><td>{pair.skill_two}</td><td>{formatCount(pair.pair_jobs)}</td><td>{formatPercent(pair.support_percentage)}</td><td>{formatDecimal(pair.lift,4)}</td><td>{formatCount(pair.salary_sample_size)}</td><td>{formatSalary(pair.average_salary_lpa)}</td><td>{formatPercent(pair.salary_coverage_percentage)}</td></tr>)}
                    </AnalyticsTable>
                </AnalyticsPanel>
            </>}
        </>
    );
}

function RolePairs() {
    const {params} = useJobFilters();
    const [topN,setTopN] = useState(10);
    const query = useQuery({
        queryKey:["role-skill-pairs",params,topN],
        queryFn:({signal}) => apiGet<RolePairResponse>("/skills/role-pairs",{...params,top_n:topN},signal),
    });
    const data = query.data;
    return (
        <>
            <AnalyticsPanel title="Role-level pair ranking" detail="Each role is ranked independently." action={<button type="button" className="ui-button ui-button-secondary" disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>}>
                <label className="analytics-control"><span>Top pairs per role</span><select value={topN} onChange={event=>setTopN(Number(event.target.value))}>{[5,10,15,25].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
            </AnalyticsPanel>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={() => void query.refetch()}/>
            {data && <>
                <AnalyticsMetrics items={[
                    {label:"Selected postings",value:formatCount(data.total_jobs)},
                    {label:"Role categories",value:formatCount(data.total_roles)},
                    {label:"Returned pairs",value:formatCount(data.items.length)},
                    {label:"Query source",value:data.source === "summary" ? "Summary" : "Dynamic"},
                ]}/>
                <AnalyticsPanel title="Role skill combinations">
                    <AnalyticsTable headers={["Role","Rank","Skill one","Skill two","Pair jobs","Role support"]} empty={!data.items.length}>
                        {data.items.map(pair=><tr key={`${pair.role_id}-${pair.skill_one_id}-${pair.skill_two_id}`}><th scope="row">{pair.role_name}</th><td>{pair.pair_rank}</td><td>{pair.skill_one}</td><td>{pair.skill_two}</td><td>{formatCount(pair.pair_jobs)}</td><td>{formatPercent(pair.support_percentage)}</td></tr>)}
                    </AnalyticsTable>
                </AnalyticsPanel>
            </>}
        </>
    );
}

export default function SkillCombinationsPage() {
    const [mode,setMode] = useState<"overall"|"roles">("overall");
    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Skill combinations" description="Identify complementary skills and compare their co-occurrence across roles."/>
            <GlobalFilters/>
            <div className="analytics-segment" aria-label="Skill combination views">
                <button type="button" aria-pressed={mode==="overall"} className={mode==="overall"?"active":""} onClick={()=>setMode("overall")}>Overall pairs</button>
                <button type="button" aria-pressed={mode==="roles"} className={mode==="roles"?"active":""} onClick={()=>setMode("roles")}>Role-wise pairs</button>
            </div>
            {mode === "overall" ? <OverallPairs/> : <RolePairs/>}
        </div>
    );
}
