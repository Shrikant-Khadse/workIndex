import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatPercent, formatSalary } from "../utils/formatters";
import type { SalaryComparisonResponse, SalaryGroup, SalaryOverviewResponse, SalarySort } from "../types/salaryLocation";

export default function SalaryIntelligencePage() {
    const {params} = useJobFilters();
    const [groupBy,setGroupBy] = useState<SalaryGroup>("role");
    const [sortBy,setSortBy] = useState<SalarySort>("median");
    const [minSamples,setMinSamples] = useState(10);

    const overview = useQuery({
        queryKey:["salary-overview",params],
        queryFn:({signal}) => apiGet<SalaryOverviewResponse>("/salary/overview",params,signal),
    });
    const comparison = useQuery({
        queryKey:["salary-comparison",params,groupBy,sortBy,minSamples],
        queryFn:({signal}) => apiGet<SalaryComparisonResponse>("/salary/comparison",{
            ...params,group_by:groupBy,sort_by:sortBy,min_salary_samples:minSamples,
        },signal),
    });
    const salary = overview.data;
    const grouped = comparison.data;
    const eligible = grouped?.items.filter(item => item.meets_minimum_sample && item.median_salary_lpa !== null) ?? [];
    const chartRows = eligible.slice(0,8);

    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Salary benchmarks" description="Compare advertised annual salary midpoints and evaluate sample coverage before drawing conclusions." refreshing={overview.isFetching || comparison.isFetching} onRefresh={() => {void overview.refetch(); void comparison.refetch();}}/>
            <GlobalFilters/>
            <AnalyticsStatus pending={overview.isPending} error={overview.error} onRetry={() => void overview.refetch()}/>
            {salary && (
                <>
                    <AnalyticsMetrics items={[
                        {label:"Median salary",value:formatSalary(salary.median_salary_lpa),note:"Valid salary midpoints"},
                        {label:"Average salary",value:formatSalary(salary.average_salary_lpa)},
                        {label:"Valid salary records",value:formatCount(salary.valid_salary_jobs),note:`${formatCount(salary.total_jobs)} selected postings`},
                        {label:"Salary coverage",value:formatPercent(salary.salary_coverage_percentage),note:`${formatCount(salary.jobs_without_valid_salary)} without valid ranges`},
                    ]}/>
                    <div className="analytics-grid-two">
                        <AnalyticsPanel title="Salary bands" detail="Distribution of valid advertised salary midpoints.">
                            {salary.salary_band_distribution.length && salary.valid_salary_jobs > 0 ? (
                                <div className="salary-band-chart" role="group" aria-label="Salary midpoint band distribution">
                                    {salary.salary_band_distribution.map(band=><div className="salary-band-column" key={band.band_id} tabIndex={0} aria-label={`${band.label}: ${formatCount(band.job_count)} postings`} title={`${band.label}: ${formatCount(band.job_count)} postings`}><strong>{formatCount(band.job_count)}</strong><div><i style={{height:`${band.job_count/Math.max(1,...salary.salary_band_distribution.map(b=>b.job_count))*100}%`}}/></div><span>{band.label}</span></div>)}
                                </div>
                            ) : <p className="analytics-empty">No valid salary records in this selection.</p>}
                            <AnalyticsTable headers={["Salary band","Postings","Share"]} empty={!salary.salary_band_distribution.length}>
                                {salary.salary_band_distribution.map(band => <tr key={band.band_id}><th scope="row">{band.label}</th><td>{formatCount(band.job_count)}</td><td>{formatPercent(band.percentage)}</td></tr>)}
                            </AnalyticsTable>
                        </AnalyticsPanel>
                        <AnalyticsPanel title="Salary transparency" detail="Coverage is calculated from all selected job postings.">
                            <strong className="analytics-large-value">{formatPercent(salary.salary_coverage_percentage)}</strong>
                            <div className="analytics-track analytics-coverage-track"><span style={{width:`${Math.min(100,Math.max(0,salary.salary_coverage_percentage ?? 0))}%`}}/></div>
                            <div className="analytics-detail-row"><span>Minimum valid midpoint</span><strong>{formatSalary(salary.minimum_salary_lpa)}</strong></div>
                            <div className="analytics-detail-row"><span>Maximum valid midpoint</span><strong>{formatSalary(salary.maximum_salary_lpa)}</strong></div>
                            <AnalyticsTable headers={["Disclosure status","Postings","Share"]} empty={!salary.salary_status_distribution.length}>
                                {salary.salary_status_distribution.map(item => <tr key={item.status}><th scope="row">{item.status}</th><td>{formatCount(item.job_count)}</td><td>{formatPercent(item.percentage)}</td></tr>)}
                            </AnalyticsTable>
                            <p className="analytics-note">An undisclosed, unpaid or unparsed salary is not treated as a valid salary range.</p>
                        </AnalyticsPanel>
                    </div>
                </>
            )}
            <AnalyticsPanel title="Salary comparison" detail="Groups below the sample threshold retain their counts; benchmark figures are suppressed.">
                <div className="analytics-toolbar">
                    <label className="analytics-control"><span>Compare by</span><select value={groupBy} onChange={event=>setGroupBy(event.target.value as SalaryGroup)}><option value="role">Role</option><option value="location">Location</option><option value="work_mode">Work mode</option></select></label>
                    <label className="analytics-control"><span>Rank by</span><select value={sortBy} onChange={event=>setSortBy(event.target.value as SalarySort)}><option value="median">Median salary</option><option value="average">Average salary</option><option value="coverage">Salary coverage</option><option value="demand">Job demand</option></select></label>
                    <label className="analytics-control"><span>Minimum valid salary samples</span><select value={minSamples} onChange={event=>setMinSamples(Number(event.target.value))}>{[1,5,10,25,30,50,100,151,200].map(value => <option value={value} key={value}>{value}</option>)}</select></label>
                </div>
                <AnalyticsStatus pending={comparison.isPending} error={comparison.error} onRetry={() => void comparison.refetch()}/>
                {grouped && <>
                    <div className="analytics-row-stats">
                        <span>{formatCount(grouped.total_groups)} groups</span>
                        <span>{formatCount(grouped.groups_meeting_minimum_sample)} meet sample threshold</span>
                        <span>{formatCount(grouped.total_jobs)} selected postings</span>
                    </div>
                    {chartRows.length ? (
                        <>
                            <p className="analytics-note">Median salary for the first {chartRows.length} qualifying groups in the selected ranking (LPA).</p>
                            <ResponsiveContainer width="100%" height={Math.max(180,chartRows.length*34+50)}>
                                <BarChart data={chartRows} layout="vertical" margin={{top:8,right:12,bottom:2,left:0}}>
                                    <CartesianGrid horizontal={false} stroke="var(--color-border)" strokeDasharray="3 3"/>
                                    <XAxis type="number" tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                    <YAxis type="category" dataKey="group_label" width={132} tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                    <Tooltip/>
                                    <Bar dataKey="median_salary_lpa" name="Median salary (LPA)" fill="var(--chart-2)" radius={[0,6,6,0]} maxBarSize={24}/>
                                </BarChart>
                            </ResponsiveContainer>
                        </>
                    ) : <p className="analytics-empty">No groups meet the selected salary sample threshold.</p>}
                    <AnalyticsTable headers={["Group","Jobs","Salary samples","Coverage","Average","Median","Q1","Q3","Minimum","Maximum","Sample status"]} empty={!grouped.items.length}>
                        {grouped.items.map(item => <tr key={item.group_key}><th scope="row">{item.group_label}</th><td>{formatCount(item.total_jobs)}</td><td>{formatCount(item.valid_salary_jobs)}</td><td>{formatPercent(item.salary_coverage_percentage)}</td><td>{formatSalary(item.average_salary_lpa)}</td><td>{formatSalary(item.median_salary_lpa)}</td><td>{formatSalary(item.q1_salary_lpa)}</td><td>{formatSalary(item.q3_salary_lpa)}</td><td>{formatSalary(item.minimum_salary_lpa)}</td><td>{formatSalary(item.maximum_salary_lpa)}</td><td>{item.meets_minimum_sample ? "Meets threshold" : "Below threshold"}</td></tr>)}
                    </AnalyticsTable>
                    <p className="analytics-note">Q1 and Q3 are the reported lower and upper quartiles. These are advertised historical salary estimates, not guaranteed earnings.</p>
                </>}
            </AnalyticsPanel>
        </div>
    );
}
