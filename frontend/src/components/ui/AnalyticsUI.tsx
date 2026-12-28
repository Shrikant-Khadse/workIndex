import type { ReactNode } from "react";
import { RefreshCw } from "lucide-react";
import "../../styles/analytics-pages.css";

export function AnalyticsHeading({title, description, refreshing, onRefresh}: {
    title: string;
    description: string;
    refreshing?: boolean;
    onRefresh?: () => void;
}) {
    return (
        <header className="analytics-heading">
            <div><h1>{title}</h1><p>{description}</p></div>
            {onRefresh && <button type="button" className="ui-button ui-button-secondary" disabled={refreshing} onClick={onRefresh}>
                <RefreshCw size={15} className={refreshing ? "animate-spin" : ""}/>
                {refreshing ? "Refreshing…" : "Refresh"}
            </button>}
        </header>
    );
}

export function AnalyticsMetrics({items}: {items: {label: string; value: string; note?: string}[]}) {
    return (
        <div className="analytics-metrics">
            {items.map(item => <article key={item.label} className="premium-card analytics-metric">
                <span>{item.label}</span><strong>{item.value}</strong>{item.note && <small>{item.note}</small>}
            </article>)}
        </div>
    );
}

export function AnalyticsPanel({title, detail, action, children}: {title: string; detail?: string; action?: ReactNode; children: ReactNode}) {
    return (
        <section className="premium-card analytics-panel">
            <div className="analytics-panel-header">
                <div><h2>{title}</h2>{detail && <p>{detail}</p>}</div>
                {action}
            </div>
            {children}
        </section>
    );
}

export function AnalyticsStatus({pending, error, onRetry}: {pending: boolean; error: Error | null; onRetry: () => void}) {
    if (pending) return <div className="premium-card page-message" role="status">Loading analysis…</div>;
    if (error) return <div className="premium-card page-message" role="alert"><strong>Unable to load analysis.</strong><p className="muted-text">{error.message}</p><button className="ui-button ui-button-secondary analytics-retry" type="button" onClick={onRetry}>Retry</button></div>;
    return null;
}

export function AnalyticsTable({headers, children, empty, emptyText = "No records match the selected filters."}: {
    headers: string[];
    children: ReactNode;
    empty: boolean;
    emptyText?: string;
}) {
    return (
        <div className="analytics-table-scroll">
            <table className="analytics-table">
                <thead><tr>{headers.map((header, index) => <th key={index} scope="col">{header}</th>)}</tr></thead>
                <tbody>{empty ? <tr><td colSpan={headers.length} className="analytics-empty">{emptyText}</td></tr> : children}</tbody>
            </table>
        </div>
    );
}
