import type { QueryValue } from "./client";
import type { ReportType } from "../types/reports";

const REPORT_TYPES: ReadonlySet<string> = new Set([
    "jobs", "roles", "skills", "locations", "companies", "salary", "insights",
]);

const FILTER_KEYS = [
    "role_id", "location_id", "company_id", "skill_id", "work_mode",
    "career_stage", "min_salary_lpa", "max_salary_lpa",
] as const;

export interface PreparedReport {
    blob: Blob;
    filename: string;
}

export function isReportType(value:unknown): value is ReportType {
    return typeof value==="string" && REPORT_TYPES.has(value);
}

export function buildReportUrl(type:ReportType,params:Record<string,QueryValue>,minSamples:number):string {
    if(!isReportType(type)) throw new Error("Unsupported report type.");
    if(!Number.isInteger(minSamples) || minSamples<1 || minSamples>10000) {
        throw new Error("Minimum salary samples must be between 1 and 10,000.");
    }
    const search=new URLSearchParams();
    for(const key of FILTER_KEYS) {
        const value=params[key];
        if(value!==null && value!==undefined && value!=="") search.set(key,String(value));
    }
    search.set("min_salary_samples",String(minSamples));
    return `/api/v1/reports/export/${type}?${search.toString()}`;
}

export async function prepareReport(
    type:ReportType,
    params:Record<string,QueryValue>,
    minSamples:number,
    signal?:AbortSignal
):Promise<PreparedReport> {
    const url=buildReportUrl(type,params,minSamples);
    const response=await fetch(url,{
        signal,
        headers:{Accept:"text/csv, application/octet-stream"},
    });
    if(!response.ok) {
        const payload:unknown=await response.json().catch(()=>null);
        const detail=payload && typeof payload==="object" && "detail" in payload ? payload.detail : null;
        const message=typeof detail==="string" ? detail : Array.isArray(detail)
            ? detail.map(item=>`${Array.isArray(item?.loc) ? item.loc.join(".") : "Request"}: ${item?.msg ?? "Invalid value"}`).join("; ") : "";
        throw new Error(`Report export failed (${response.status})${message ? `: ${message}` : "."}`);
    }
    const contentType=(response.headers.get("content-type") ?? "").split(";")[0].trim().toLowerCase();
    if(!["text/csv","application/csv","application/octet-stream","application/vnd.ms-excel"].includes(contentType)) {
        throw new Error("The server did not return a CSV file. Check the backend and try again.");
    }
    // Keep the server's CSV bytes, including its encoding and sanitization.
    const blob=await response.blob();
    if(blob.size===0) throw new Error("The server returned an empty file.");
    return {blob,filename:`workindex_${type}.csv`};
}

export function startReportDownload(report:PreparedReport):void {
    const objectUrl=URL.createObjectURL(report.blob);
    const anchor=document.createElement("a");
    try {
        anchor.href=objectUrl;
        anchor.download=report.filename;
        anchor.style.display="none";
        document.body.appendChild(anchor);
        anchor.click();
    } finally {
        anchor.remove();
        // Keep the object URL alive while the browser starts its download.
        window.setTimeout(()=>URL.revokeObjectURL(objectUrl),30_000);
    }
}
