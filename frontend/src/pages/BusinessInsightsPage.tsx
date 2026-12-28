import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";

import { apiGet } from "../api/client";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus } from "../components/ui/AnalyticsUI";
import { formatCount, formatPercent, formatSalary } from "../utils/formatters";
import type { BusinessInsightItem, BusinessInsightsResponse } from "../types/insights";
import type { IdOption, JobFilterState, SearchOptions } from "../types/filters";

const targets = new Map<string,string>([
    ["dashboard","/"], ["","/"],
    ["roles","/roles"], ["skills","/skills"],
    ["skill-combinations","/skill-combinations"], ["salary","/salary"],
    ["locations","/locations"], ["companies","/companies"],
    ["career","/career"], ["jobs","/jobs"], ["reports","/reports"],
]);

function destination(insight:BusinessInsightItem):string|undefined {
    return targets.get(insight.target_page.trim().replace(/^\/+|\/+$/g,""));
}

function filterId(value:BusinessInsightItem["filter_value"]):number|null {
    const id=typeof value==="number" ? value : typeof value==="string" && /^[1-9]\d*$/.test(value) ? Number(value) : NaN;
    return Number.isSafeInteger(id) && id>0 ? id : null;
}

function canDrillDown(insight:BusinessInsightItem):boolean {
    switch(insight.filter_key) {
        case "role_id":
        case "location_id":
            return filterId(insight.filter_value)!==null;
        case "company_id":
        case "skill_id":
            return filterId(insight.filter_value)!==null && Boolean(insight.entity_label?.trim());
        case "career_stage":
            return ["all","fresher","early_career","experienced","unknown"].some(value=>value===insight.filter_value);
        case "work_mode":
            return ["On-site","Remote","Hybrid"].some(value=>value===insight.filter_value);
        default:
            return false;
    }
}

async function resolveOption(kind:"companies"|"skills",id:number,label:string):Promise<IdOption> {
    const limit=50;
    let offset=0;
    // Resolve the backend's exact ID, not a substring match or an invented global count.
    for (;;) {
        const data=await apiGet<SearchOptions>(`/filters/${kind}`,{search:label.trim().slice(0,100),limit,offset});
        const found=data.items.find(item=>item.value===id);
        if(found) return found;
        if(!data.has_more || !data.items.length) break;
        offset+=limit;
    }
    throw new Error("Could not resolve this filter. Open the related analysis and select the entity manually.");
}

async function filtersForInsight(filters:JobFilterState,insight:BusinessInsightItem):Promise<JobFilterState> {
    const next={...filters};
    if(!canDrillDown(insight)) return next;
    const id=filterId(insight.filter_value);
    const value=insight.filter_value;
    switch(insight.filter_key) {
        case "role_id":
            next.role_id=id;
            break;
        case "location_id":
            next.location_id=id;
            break;
        case "company_id":
            if(id!==null && insight.entity_label) next.company=filters.company?.value===id ? filters.company : await resolveOption("companies",id,insight.entity_label);
            break;
        case "skill_id":
            if(id!==null && insight.entity_label) next.skill=filters.skill?.value===id ? filters.skill : await resolveOption("skills",id,insight.entity_label);
            break;
        case "career_stage":
            if(value==="all" || value==="fresher" || value==="early_career" || value==="experienced" || value==="unknown") next.career_stage=value;
            break;
        case "work_mode":
            if(value==="On-site" || value==="Remote" || value==="Hybrid") next.work_mode=value;
            break;
    }
    return next;
}

function metricLabel(item:BusinessInsightItem):string {
    switch(item.metric_unit) {
        case "percentage": return formatPercent(item.metric_value);
        case "lpa": return formatSalary(item.metric_value);
        default: return formatCount(item.metric_value);
    }
}

function InsightCard({item,busy,loadingId,onExplore,onView}: {
    item:BusinessInsightItem;
    busy:boolean;
    loadingId:string|undefined;
    onExplore:(item:BusinessInsightItem)=>void;
    onView:(path:string)=>void;
}) {
    const path=destination(item);
    const narrow=canDrillDown(item);
    const hasRatio=item.numerator!=null && item.denominator!=null && item.denominator>0;
    const ratio=hasRatio ? 100*(item.numerator ?? 0)/(item.denominator ?? 1) : null;

    return <article className="premium-card analytics-panel" style={{display:"flex",flexDirection:"column",gap:10}}>
        <div style={{fontSize:11,color:"var(--color-text-secondary)"}}>{item.category}</div>
        <h2 style={{fontFamily:"var(--font-heading)",fontSize:22,lineHeight:1.2,letterSpacing:"-.03em"}}>{item.title}</h2>
        <div className="analytics-large-value" style={{fontSize:"clamp(28px,3vw,42px)"}}>{metricLabel(item)}</div>
        {item.entity_label && <strong style={{fontSize:15,overflowWrap:"anywhere"}}>{item.entity_label}</strong>}
        <p style={{fontSize:13,lineHeight:1.6,color:"var(--color-text-secondary)"}}>{item.description}</p>
        {ratio!==null && item.numerator!=null && item.denominator!=null && <>
            <div className="analytics-track" aria-hidden="true"><span style={{width:`${Math.min(100,Math.max(0,ratio))}%`}}/></div>
            <div style={{display:"flex",justifyContent:"space-between",flexWrap:"wrap",gap:6,fontSize:11,color:"var(--color-text-secondary)"}}><span>{formatCount(item.numerator)} of {formatCount(item.denominator)} relevant postings</span><strong>{formatPercent(ratio)}</strong></div>
        </>}
        {item.sample_size!=null && <div className="analytics-row-stats" style={{marginBottom:0}}><span>Sample: {formatCount(item.sample_size)} records</span></div>}
        {path!==undefined && <div className="analytics-toolbar" style={{marginTop:"auto",paddingTop:7,marginBottom:0}}>
            {narrow && <button type="button" className="ui-button ui-button-primary" disabled={busy} onClick={()=>onExplore(item)}>{busy && loadingId===item.insight_id ? "Opening…" : "Explore filtered"}<ArrowUpRight size={15}/></button>}
            <button type="button" className="ui-button ui-button-secondary" disabled={busy} onClick={()=>onView(path)}>View analysis<ArrowUpRight size={15}/></button>
        </div>}
    </article>;
}

export default function BusinessInsightsPage() {
    const {params,filters,setFilters}=useJobFilters();
    const navigate=useNavigate();
    const mounted=useRef(true);
    useEffect(()=>{mounted.current=true;return ()=>{mounted.current=false;};},[]);
    const [minSamples,setMinSamples]=useState(10);
    const [category,setCategory]=useState("");
    const query=useQuery({
        queryKey:["business-insights",params,minSamples],
        queryFn:({signal})=>apiGet<BusinessInsightsResponse>("/insights",{...params,min_salary_samples:minSamples},signal),
    });
    const data=query.data;
    const items=data?.insights ?? [];
    const categories=Array.from(new Set(items.map(item=>item.category)));
    const activeCategory=categories.includes(category) ? category : "";
    const shown=activeCategory ? items.filter(item=>item.category===activeCategory) : items;

    const drillDown=useMutation({
        mutationFn:async ({insight,scope}:{insight:BusinessInsightItem;scope:JobFilterState})=>{
            const path=destination(insight);
            if(path===undefined) throw new Error("No related page available.");
            const next=await filtersForInsight(scope,insight);
            return {path,next};
        },
        onSuccess:({path,next})=>{
            if(!mounted.current) return;
            setFilters(next);
            navigate(path);
        },
        retry:false,
    });

    const snapshot=data?.snapshot_start && data?.snapshot_end
        ? data.snapshot_start===data.snapshot_end ? data.snapshot_start : `${data.snapshot_start} to ${data.snapshot_end}`
        : data?.snapshot_start || data?.snapshot_end || "Not available for this selection";
    const salarySuppressed=data && data.total_jobs>0 && data.valid_salary_jobs<data.min_salary_samples;

    return <div className="analytics-page">
        <AnalyticsHeading title="Market insights" description="Explore evidence-based findings about hiring demand, fresher access, skills and salary coverage." refreshing={query.isFetching} onRefresh={()=>void query.refetch()}/>
        <GlobalFilters/>
        <AnalyticsPanel title="Insight settings">
            <div className="analytics-toolbar">
                <label className="analytics-control"><span>Minimum valid salary records</span><select value={minSamples} onChange={event=>setMinSamples(Number(event.target.value))}>{[1,5,10,25,50,100,151,250,500,1000,2500].map(n=><option key={n} value={n}>{formatCount(n)}</option>)}</select></label>
                <label className="analytics-control"><span>Insight category</span><select value={activeCategory} onChange={event=>setCategory(event.target.value)} disabled={!categories.length}><option value="">All categories</option>{categories.map(name=><option key={name} value={name}>{name}</option>)}</select></label>
            </div>
            <p className="analytics-note">Minimum salary records controls whether the median salary insight is shown. Category only filters the displayed findings.</p>
        </AnalyticsPanel>
        <AnalyticsStatus pending={query.isPending} error={query.error} onRetry={()=>void query.refetch()}/>
        {data && !query.isError && <>
            <AnalyticsMetrics items={[
                {label:"Selected postings",value:formatCount(data.total_jobs)},
                {label:"Fresher postings",value:formatCount(data.fresher_jobs)},
                {label:"Early-career postings",value:formatCount(data.early_career_jobs),note:"Includes freshers"},
                {label:"Valid salary records",value:formatCount(data.valid_salary_jobs),note:data.total_jobs ? formatPercent(100*data.valid_salary_jobs/data.total_jobs)+" coverage" : "No selected postings"},
            ]}/>
            {salarySuppressed && <div className="premium-card analytics-panel" role="status"><strong>Median salary insight unavailable</strong><p className="analytics-note">Only {formatCount(data.valid_salary_jobs)} valid salary records meet the current market filters. The selected minimum is {formatCount(data.min_salary_samples)}. Lower the minimum or broaden the market filters to include more records.</p></div>}
            <div className="analytics-toolbar" style={{justifyContent:"space-between",alignItems:"center",marginBottom:0}}>
                <h2 style={{fontFamily:"var(--font-heading)",fontSize:24}}>Market findings</h2><span className="analytics-note">{formatCount(shown.length)} of {formatCount(data.total_insights)} insights</span>
            </div>
            {drillDown.isError && <div className="premium-card analytics-panel" role="alert"><strong>Unable to open filtered analysis</strong><p className="analytics-note">{drillDown.error.message}</p><button type="button" className="ui-button ui-button-secondary" onClick={()=>drillDown.reset()}>Dismiss</button></div>}
            {shown.length ? <div style={{display:"grid",gap:12,gridTemplateColumns:"repeat(auto-fit,minmax(min(100%,270px),1fr))",alignItems:"stretch"}}>{shown.map(item=><InsightCard key={item.insight_id} item={item} busy={drillDown.isPending} loadingId={drillDown.variables?.insight.insight_id} onExplore={insight=>drillDown.mutate({insight,scope:filters})} onView={path=>navigate(path)}/>)}</div> : <div className="premium-card analytics-empty">No insights available for the selected market. Change the market filters to explore another segment.</div>}
            <p className="analytics-note">“View analysis” keeps the applied market filters. “Explore filtered” also applies the insight's supplied filter to the shared workspace. Reset market filters to return to the full dataset.</p>
            <p className="analytics-note">Dataset snapshot: {snapshot}. Findings are deterministic calculations from recorded historical postings, not live demand forecasts. Salary benchmarks use only valid advertised annual salary ranges.</p>
        </>}
    </div>;
}
