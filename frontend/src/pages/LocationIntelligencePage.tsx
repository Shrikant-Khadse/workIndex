import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatPercent } from "../utils/formatters";
import type { LocationAnalyticsResponse, LocationBreakdownResponse, LocationSort } from "../types/salaryLocation";

export default function LocationIntelligencePage() {
    const {params} = useJobFilters();
    const [sortBy,setSortBy] = useState<LocationSort>("demand");
    const [minJobs,setMinJobs] = useState(1);
    const [selectedId,setSelectedId] = useState<number | null>(null);
    const [topN,setTopN] = useState(5);

    const overview = useQuery({
        queryKey:["location-intelligence",params,sortBy,minJobs],
        queryFn:({signal}) => apiGet<LocationAnalyticsResponse>("/locations/overview",{
            ...params,sort_by:sortBy,min_jobs:minJobs,
        },signal),
    });
    const data = overview.data;
    const locations = data?.locations ?? [];
    const selectable = locations.filter(item=>item.location_id !== null);
    const selected = selectable.find(item=>item.location_id === selectedId) ?? selectable[0];
    const activeId = selected?.location_id ?? null;

    const breakdown = useQuery({
        queryKey:["location-breakdown",params,activeId,minJobs,topN],
        queryFn:({signal}) => apiGet<LocationBreakdownResponse>("/locations/breakdown",{
            ...params,location_id:activeId,min_jobs:minJobs,top_n:topN,
        },signal),
        enabled:activeId !== null,
    });
    const detail = breakdown.data;

    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Location analysis" description="Compare hiring demand and fresher opportunities across normalized location labels." refreshing={overview.isFetching || breakdown.isFetching} onRefresh={() => {void overview.refetch(); if(activeId !== null) void breakdown.refetch();}}/>
            <GlobalFilters/>
            <AnalyticsPanel title="Location ranking">
                <div className="analytics-toolbar">
                    <label className="analytics-control"><span>Rank by</span><select value={sortBy} onChange={event=>setSortBy(event.target.value as LocationSort)}><option value="demand">Total job demand</option><option value="fresher_jobs">Fresher job count</option><option value="fresher_percentage">Fresher share</option><option value="remote_jobs">Remote job count</option><option value="salary_coverage">Salary coverage</option></select></label>
                    <label className="analytics-control"><span>Minimum postings per location</span><select value={minJobs} onChange={event=>setMinJobs(Number(event.target.value))}>{[1,10,25,50,100,250,500,1000].map(value=><option value={value} key={value}>{formatCount(value)}</option>)}</select></label>
                </div>
            </AnalyticsPanel>
            <AnalyticsStatus pending={overview.isPending} error={overview.error} onRetry={() => void overview.refetch()}/>
            {data && <>
                <AnalyticsMetrics items={[
                    {label:"Selected postings",value:formatCount(data.total_jobs)},
                    {label:"Location labels",value:formatCount(data.total_location_labels),note:`${formatCount(data.qualifying_groups)} groups meet threshold`},
                    {label:"Fresher postings",value:formatCount(data.total_fresher_jobs)},
                    {label:"Remote work-mode jobs",value:formatCount(data.total_remote_jobs),note:`${formatCount(data.remote_location_label_jobs)} tagged with Remote location`},
                ]}/>
                <div className="analytics-grid-two">
                    <AnalyticsPanel title="Location demand" detail="First 10 locations in the selected ranking, including labeled Remote if present.">
                        {locations.length ? <ResponsiveContainer width="100%" height={Math.max(200,Math.min(10,locations.length)*34+35)}>
                            <BarChart layout="vertical" data={locations.slice(0,10)} margin={{top:5,right:8,bottom:0,left:0}}>
                                <CartesianGrid horizontal={false} stroke="var(--color-border)" strokeDasharray="3 3"/>
                                <XAxis type="number" allowDecimals={false} tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                <YAxis type="category" dataKey="city_name" width={110} tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                <Tooltip/>
                                <Bar dataKey="total_jobs" name="Total postings" fill="var(--chart-1)" radius={[0,5,5,0]} maxBarSize={16}/>
                                <Bar dataKey="fresher_jobs" name="Fresher postings (subset)" fill="var(--chart-2)" radius={[0,5,5,0]} maxBarSize={16}/>
                            </BarChart>
                        </ResponsiveContainer> : <p className="analytics-empty">No locations meet the selected criteria.</p>}
                    </AnalyticsPanel>
                    <AnalyticsPanel title="Location breakdown" detail="Inspect the roles and skills demanded within a location.">
                        <div className="analytics-toolbar">
                            <label className="analytics-control"><span>Location</span><select disabled={!selectable.length} value={activeId ?? ""} onChange={event=>setSelectedId(Number(event.target.value))}>
                                {!selectable.length && <option value="">No selectable location</option>}
                                {selectable.map(item=><option key={item.location_id} value={item.location_id ?? ""}>{item.city_name}</option>)}
                            </select></label>
                            <label className="analytics-control"><span>Top skills</span><select value={topN} onChange={event=>setTopN(Number(event.target.value))}>{[5,10,15,25].map(n=><option value={n} key={n}>{n}</option>)}</select></label>
                        </div>
                        {selected && <div className="analytics-row-stats">
                            <span>{formatCount(selected.total_jobs)} jobs</span>
                            <span>{formatCount(selected.fresher_jobs)} fresher jobs</span>
                            <span>{formatPercent(selected.fresher_percentage)} fresher share</span>
                        </div>}
                        {activeId !== null ? (
                            <>
                                <AnalyticsStatus pending={breakdown.isPending} error={breakdown.error} onRetry={() => void breakdown.refetch()}/>
                                {detail && <>
                                    <h3>Role distribution</h3>
                                    <AnalyticsTable headers={["Role","Postings","Fresher","Share"]} empty={!detail.role_items.length}>
                                        {detail.role_items.map(item=><tr key={`${item.location_id}-${item.role_id}`}><th scope="row">{item.role_name}</th><td>{formatCount(item.role_jobs)}</td><td>{formatCount(item.fresher_jobs)}</td><td>{formatPercent(item.role_share_percentage)}</td></tr>)}
                                    </AnalyticsTable>
                                    <h3 style={{marginTop:18,marginBottom:10}}>Top skills</h3>
                                    <div className="analytics-bars">
                                        {detail.skill_items.map(item=><div className="analytics-bar-item" key={`${item.location_id}-${item.skill_id}`}><div><span>{item.skill_name}</span><strong>{formatCount(item.jobs_requiring_skill)}</strong></div><div className="analytics-track"><span style={{width:`${Math.min(100,Math.max(0,item.demand_percentage))}%`}}/></div><small>{formatPercent(item.demand_percentage)} of location postings</small></div>)}
                                        {!detail.skill_items.length && <p className="analytics-empty">No recorded skills for this location.</p>}
                                    </div>
                                </>}
                            </>
                        ) : <p className="analytics-empty">Select a recorded location with an ID to view its breakdown.</p>}
                    </AnalyticsPanel>
                </div>
                <AnalyticsPanel title="Location comparison" detail="Remote is a normalized location label, not a city; remote work mode is tracked separately.">
                    <AnalyticsTable headers={["Rank","Location","Total jobs","Fresher jobs","Fresher share","Market share","Remote jobs","Company labels","Salary samples","Salary coverage"]} empty={!locations.length}>
                        {locations.map(item=><tr key={`${item.location_id ?? "unknown"}-${item.city_name}`}><td>{item.location_rank}</td><th scope="row">{item.city_name}</th><td>{formatCount(item.total_jobs)}</td><td>{formatCount(item.fresher_jobs)}</td><td>{formatPercent(item.fresher_percentage)}</td><td>{formatPercent(item.market_share_percentage)}</td><td>{formatCount(item.remote_jobs)}</td><td>{formatCount(item.company_labels)}</td><td>{formatCount(item.valid_salary_jobs)}</td><td>{formatPercent(item.salary_coverage_percentage)}</td></tr>)}
                    </AnalyticsTable>
                </AnalyticsPanel>
            </>}
        </div>
    );
}
