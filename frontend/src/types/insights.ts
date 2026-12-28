export type InsightMetricUnit = "count" | "percentage" | "lpa";

export interface BusinessInsightItem {
    insight_id: string;
    category: string;
    title: string;
    description: string;
    metric_value: number;
    metric_unit: InsightMetricUnit;
    numerator?: number | null;
    denominator?: number | null;
    sample_size?: number | null;
    entity_label?: string | null;
    target_page: string;
    filter_key?: string | null;
    filter_value?: number | string | null;
}

export interface BusinessInsightsResponse {
    total_jobs: number;
    fresher_jobs: number;
    early_career_jobs: number;
    valid_salary_jobs: number;
    snapshot_start: string | null;
    snapshot_end: string | null;
    min_salary_samples: number;
    total_insights: number;
    insights: BusinessInsightItem[];
}
