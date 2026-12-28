import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FileSpreadsheet } from "lucide-react";

import { apiGet } from "../api/client";
import { isReportType, prepareReport, startReportDownload } from "../api/reports";
import { useJobFilters } from "../context/JobFilterContext";
import GlobalFilters from "../components/filters/GlobalFilters";
import { AnalyticsHeading, AnalyticsMetrics, AnalyticsPanel, AnalyticsStatus } from "../components/ui/AnalyticsUI";
import { formatCount } from "../utils/formatters";
import type { DashboardOverview } from "../types/dashboard";
import type { ReportCatalogItem, ReportCatalogResponse, ReportType } from "../types/reports";

type DownloadState = {
    status:"preparing"|"started"|"cancelled"|"error";
    title:string;
    message:string;
};

function ReportCard({item,busy,active,onDownload}: {
    item:ReportCatalogItem;
    busy:boolean;
    active:boolean;
    onDownload:(item:ReportCatalogItem)=>void;
}) {
    const supported=isReportType(item.report_type) && (item.file_format ?? "CSV").toUpperCase()==="CSV";
    return <article className="premium-card analytics-panel" style={{display:"flex",flexDirection:"column",gap:12}}>
        <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",gap:8}}>
            <div style={{display:"grid",placeItems:"center",width:42,height:42,borderRadius:"var(--radius-sm)",background:"var(--color-tile)",color:"var(--color-primary)"}}><FileSpreadsheet size={21} strokeWidth={1.7} aria-hidden="true"/></div>
            <span className="analytics-note" style={{marginTop:0}}>{item.file_format ?? "CSV"}</span>
        </div>
        <h2 style={{fontFamily:"var(--font-heading)",fontSize:23,lineHeight:1.2,letterSpacing:"-.03em"}}>{item.title}</h2>
        <p style={{fontSize:13,lineHeight:1.6,color:"var(--color-text-secondary)"}}>{item.description}</p>
        {!supported && <p className="analytics-note">This report format is not supported by the current frontend.</p>}
        <button type="button" className="ui-button ui-button-primary" disabled={busy || !supported} onClick={()=>onDownload(item)} style={{alignSelf:"flex-start",marginTop:"auto"}}>
            <Download size={16} aria-hidden="true"/>{active ? "Preparing…" : "Download CSV"}
        </button>
    </article>;
}

export default function ReportsPage() {
    const {params,activeCount}=useJobFilters();
    const [minSamples,setMinSamples]=useState(10);
    const [activeType,setActiveType]=useState<ReportType|null>(null);
    const [status,setStatus]=useState<DownloadState|null>(null);
    const controllerRef=useRef<AbortController|null>(null);

    useEffect(()=>()=> {
        controllerRef.current?.abort();
        controllerRef.current=null;
    },[]);

    const catalog=useQuery({
        queryKey:["report-catalog"],
        queryFn:({signal})=>apiGet<ReportCatalogResponse>("/reports/catalog",{},signal),
        staleTime:5*60_000,
    });
    const scope=useQuery({
        queryKey:["reports-market-scope",params],
        queryFn:({signal})=>apiGet<DashboardOverview>("/dashboard/overview",params,signal),
    });
    const reports=catalog.data?.reports ?? [];
    const selection=scope.data;

    async function download(item:ReportCatalogItem) {
        if(controllerRef.current || !isReportType(item.report_type) || (item.file_format ?? "CSV").toUpperCase()!=="CSV") return;
        const controller=new AbortController();
        controllerRef.current=controller;
        const requestedScope={...params};
        const requestedSamples=minSamples;
        const scopeLabel=activeCount>0 ? `${activeCount} active market filters` : "all market filters reset";
        setActiveType(item.report_type);
        setStatus({status:"preparing",title:item.title,message:`Preparing CSV using ${scopeLabel}.`});
        try {
            const report=await prepareReport(item.report_type,requestedScope,requestedSamples,controller.signal);
            if(controllerRef.current!==controller) return;
            if(controller.signal.aborted) throw new DOMException("Cancelled","AbortError");
            startReportDownload(report);
            setStatus({status:"started",title:item.title,message:`Download started: ${report.filename} (${(report.blob.size/1024).toFixed(1)} KB). Check your browser's downloads. Scope: ${scopeLabel}.`});
        } catch(error) {
            if(controllerRef.current!==controller) return;
            if(controller.signal.aborted) {
                setStatus({status:"cancelled",title:item.title,message:"Report request cancelled. No new download was started."});
            } else {
                setStatus({status:"error",title:item.title,message:error instanceof Error ? error.message : "Unable to prepare the report."});
            }
        } finally {
            if(controllerRef.current===controller) {
                controllerRef.current=null;
                setActiveType(null);
            }
        }
    }

    return <div className="analytics-page">
        <AnalyticsHeading title="Reports" description="Export filtered historical job market data for offline analysis in Excel, Power BI or Python." refreshing={catalog.isFetching || scope.isFetching} onRefresh={()=>{void catalog.refetch();void scope.refetch();}}/>
        <GlobalFilters/>
        <AnalyticsPanel title="Export settings" detail="Exports use the applied market filters at the moment you click Download. They include all matching records, not just the current page of another module.">
            <div className="analytics-toolbar" style={{alignItems:"center"}}>
                <label className="analytics-control"><span>Minimum salary samples</span><select value={minSamples} onChange={event=>setMinSamples(Number(event.target.value))}>{[1,5,10,25,50,100,151,250,500,1000].map(n=><option value={n} key={n}>{formatCount(n)}</option>)}</select></label>
                <span className="analytics-note" style={{marginTop:14}}>{activeCount ? `${activeCount} active market filters` : "Full historical dataset selected"}</span>
            </div>
            <p className="analytics-note">The minimum salary sample setting is passed to the backend for salary-related reporting. It does not change which job postings match the global filters.</p>
        </AnalyticsPanel>
        <AnalyticsStatus pending={scope.isPending} error={scope.error} onRetry={()=>void scope.refetch()}/>
        {selection && !scope.isError && <>
            <AnalyticsMetrics items={[
                {label:"Selected postings",value:formatCount(selection.total_jobs)},
                {label:"Fresher postings",value:formatCount(selection.fresher_jobs)},
                {label:"Valid salary records",value:formatCount(selection.valid_salary_jobs)},
                {label:"Available CSV reports",value:catalog.data ? formatCount(catalog.data.total_reports) : "—"},
            ]}/>
            {selection.total_jobs===0 && <p className="analytics-note" role="status">No postings match the applied filters. Exports may contain headers only. Broaden the filters to include data.</p>}
        </>}
        {status && <div className="premium-card analytics-panel" role={status.status==="error" ? "alert" : "status"} style={{borderColor:status.status==="error" ? "var(--color-border)" : undefined}}>
            <div style={{display:"flex",alignItems:"flex-start",gap:12,justifyContent:"space-between",flexWrap:"wrap"}}>
                <div><strong>{status.title} — {status.status==="preparing" ? "Preparing" : status.status==="started" ? "Download started" : status.status==="cancelled" ? "Cancelled" : "Export failed"}</strong><p className="analytics-note">{status.message}</p></div>
                {activeType!==null ? <button type="button" className="ui-button ui-button-secondary" onClick={()=>controllerRef.current?.abort()}>Cancel download</button> : <button type="button" className="ui-button ui-button-secondary" onClick={()=>setStatus(null)}>Dismiss</button>}
            </div>
        </div>}
        <AnalyticsStatus pending={catalog.isPending} error={catalog.error} onRetry={()=>void catalog.refetch()}/>
        {catalog.data && !catalog.isError && <>
            <div className="analytics-toolbar" style={{justifyContent:"space-between",alignItems:"center",marginBottom:0}}><h2 style={{fontFamily:"var(--font-heading)",fontSize:24}}>Available reports</h2><span className="analytics-note">{formatCount(catalog.data.total_reports)} CSV exports</span></div>
            {reports.length ? <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(min(100%,255px),1fr))",gap:12,alignItems:"stretch"}}>
                {reports.map(item=><ReportCard key={item.report_type} item={item} busy={activeType!==null} active={activeType===item.report_type} onDownload={item=>void download(item)}/>)}
            </div> : <div className="premium-card analytics-empty">No downloadable reports are currently listed by the backend.</div>}
        </>}
        <p className="analytics-note">Dataset snapshot: 10 June 2025. These are historical data exports, not a live feed. The reports retain the backend's CSV formatting, including protection against spreadsheet formula interpretation.</p>
    </div>;
}
