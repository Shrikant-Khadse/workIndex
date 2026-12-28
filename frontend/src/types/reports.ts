export type ReportType = "jobs" | "roles" | "skills" | "locations" | "companies" | "salary" | "insights";

export interface ReportCatalogItem {
    report_type: ReportType;
    title: string;
    description: string;
    file_format?: string;
}

export interface ReportCatalogResponse {
    total_reports: number;
    reports: ReportCatalogItem[];
}
