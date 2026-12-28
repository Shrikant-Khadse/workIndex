import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus, AnalyticsTable } from "../components/ui/AnalyticsUI";
import { formatCount, formatPercent, formatSalary } from "../utils/formatters";
import type { RoleAnalyticsResponse, RoleSkill } from "../types/market";

export default function RoleIntelligencePage() {
    const {params} = useJobFilters();
    const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
    const [topN, setTopN] = useState(8);
    const query = useQuery({
        queryKey:["role-intelligence", params, topN],
        queryFn: async ({signal}) => {
            const [overview, topSkills] = await Promise.all([
                apiGet<RoleAnalyticsResponse>("/roles/overview", params, signal),
                apiGet<RoleSkill[]>("/roles/top-skills", {...params, top_n: topN}, signal),
            ]);
            return {overview, topSkills};
        },
    });

    const data = query.data;
    const roles = data?.overview.roles ?? [];
    const activeRole = roles.find(role => role.role_id === selectedRoleId) ?? roles[0];
    const roleSkills = data?.topSkills.filter(skill => skill.role_id === activeRole?.role_id) ?? [];
    const fresherTotal = roles.reduce((sum, role) => sum + role.fresher_jobs, 0);
    const validSalaryTotal = roles.reduce((sum, role) => sum + role.valid_salary_jobs, 0);

    return (
        <div className="analytics-page">
            <AnalyticsHeading title="Role analysis" description="Compare role demand, fresher opportunities, and advertised salaries." refreshing={query.isFetching} onRefresh={() => void query.refetch()}/>
            <GlobalFilters/>
            <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={() => void query.refetch()}/>
            {data && (
                <>
                    <AnalyticsMetrics items={[
                        {label:"Job postings", value:formatCount(data.overview.total_jobs)},
                        {label:"Role categories", value:formatCount(data.overview.total_roles)},
                        {label:"Fresher opportunities", value:formatCount(fresherTotal)},
                        {label:"Valid salary records", value:formatCount(validSalaryTotal)},
                    ]}/>
                    <div className="analytics-grid-two">
                        <AnalyticsPanel title="Role demand" detail="Fresher postings are included within total postings.">
                            {roles.length ? <ResponsiveContainer width="100%" height={300}>
                                <BarChart data={roles} layout="vertical" margin={{left:0,right:8,top:5,bottom:4}}>
                                    <CartesianGrid horizontal={false} stroke="var(--color-border)" strokeDasharray="3 3"/>
                                    <XAxis type="number" tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                    <YAxis type="category" dataKey="role_name" width={130} tick={{fontSize:10}} tickLine={false} axisLine={false}/>
                                    <Tooltip/>
                                    <Bar dataKey="total_jobs" name="Total postings" fill="var(--chart-1)" radius={[0,5,5,0]} maxBarSize={17}/>
                                    <Bar dataKey="fresher_jobs" name="Fresher postings" fill="var(--chart-2)" radius={[0,5,5,0]} maxBarSize={17}/>
                                </BarChart>
                            </ResponsiveContainer> : <p className="analytics-empty">No roles match the filters.</p>}
                        </AnalyticsPanel>
                        <AnalyticsPanel title="Role-specific skills" detail="Select a role to inspect its leading skills." action={
                            <label className="analytics-control"><span>Skills per role</span><select value={topN} onChange={event => setTopN(Number(event.target.value))}>{[5,8,10,15,25].map(n => <option key={n} value={n}>{n}</option>)}</select></label>
                        }>
                            {activeRole ? (
                                <>
                                    <label className="analytics-control analytics-wide-control"><span>Inspect role</span><select value={activeRole?.role_id ?? ""} onChange={event => setSelectedRoleId(Number(event.target.value))}>{roles.map(role => <option key={role.role_id} value={role.role_id}>{role.role_name}</option>)}</select></label>
                                    <div className="analytics-row-stats">
                                        <span>{formatCount(activeRole.total_jobs)} jobs</span>
                                        <span>{formatPercent(activeRole.fresher_percentage)} fresher share</span>
                                        <span>{formatSalary(activeRole.median_salary_lpa)} median</span>
                                    </div>
                                    <div className="analytics-bars">
                                        {roleSkills.map(skill => <div key={skill.skill_id} className="analytics-bar-item"><div><span>{skill.skill_name}</span><strong>{formatCount(skill.jobs_requiring_skill)}</strong></div><div className="analytics-track"><span style={{width:`${Math.max(0,Math.min(100,skill.demand_percentage))}%`}}/></div><small>{formatPercent(skill.demand_percentage)} of this role</small></div>)}
                                        {!roleSkills.length && <p className="analytics-empty">No skills recorded for this selection.</p>}
                                    </div>
                                </>
                            ) : <p className="analytics-empty">No matching role to inspect.</p>}
                        </AnalyticsPanel>
                    </div>
                    <AnalyticsPanel title="Role comparison" detail="Salary figures are valid advertised midpoint samples, not guaranteed salaries.">
                        <AnalyticsTable headers={["Role", "Total jobs", "Market share", "Fresher jobs", "Fresher share", "Early career", "Salary samples", "Median salary", "Salary coverage"]} empty={!roles.length}>
                            {roles.map(role => <tr key={role.role_id}><th scope="row">{role.role_name}</th><td>{formatCount(role.total_jobs)}</td><td>{formatPercent(role.market_share_percentage)}</td><td>{formatCount(role.fresher_jobs)}</td><td>{formatPercent(role.fresher_percentage)}</td><td>{formatCount(role.early_career_jobs)}</td><td>{formatCount(role.valid_salary_jobs)}</td><td>{formatSalary(role.median_salary_lpa)}</td><td>{formatPercent(role.salary_coverage_percentage)}</td></tr>)}
                        </AnalyticsTable>
                    </AnalyticsPanel>
                </>
            )}
        </div>
    );
}
