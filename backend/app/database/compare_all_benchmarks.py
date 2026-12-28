"""WorkIndex: validate and compare all three SQL benchmark stages."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PERFORMANCE = ROOT / "data" / "reports" / "performance"
OUTPUT = PERFORMANCE / "final_comparison"
STAGES = {
    "baseline": "analysis_queries.sql",
    "optimized": "optimized_analysis_queries.sql",
    "summary": "summary_analysis_queries.sql",
}
EXPECTED_IDS = {10, 19, 34, 37, 60, 71, 84, 88, 90, 91, 92, 93, 100, 102}
REWRITTEN_IDS = {34, 37, 60, 71, 84, 90, 91, 92, 93, 100}
SUMMARY_IDS = {84, 88, 90, 91, 93}
METADATA_FIELDS = (
    "mysql_version", "database_name", "database_user", "job_postings", "job_skills"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index_rows(rows, label):
    result = {}
    for row in rows:
        q = int(row["query_id"])
        if q in result:
            raise ValueError(f"Duplicate query {q} in {label}")
        result[q] = row
    if set(result) != EXPECTED_IDS:
        raise ValueError(f"Incorrect query IDs in {label}: {sorted(result)}")
    return result


def read_stage(stage, sql_name):
    folder = PERFORMANCE / stage
    json_path = folder / f"{stage}_benchmark.json"
    csv_path = folder / f"{stage}_benchmark.csv"
    with json_path.open(encoding="utf-8-sig") as file:
        report = json.load(file)
    with csv_path.open(encoding="utf-8-sig", newline="") as file:
        csv_rows = index_rows(csv.DictReader(file), csv_path.name)
    rows = index_rows(report["results"], json_path.name)
    if report["benchmark_type"] != stage or int(report["total_queries"]) != len(EXPECTED_IDS):
        raise ValueError(f"Unexpected benchmark metadata in {json_path.name}")
    meta = report["database_metadata"]
    for field in METADATA_FIELDS:
        if field not in meta:
            raise ValueError(f"Missing {field} in {json_path.name}")
    sql_hash = sha256(ROOT / "sql" / sql_name)
    if str(meta["sql_file_sha256"]).lower() != sql_hash:
        raise ValueError(f"{stage}: SQL file hash does not match benchmark report")
    for q, row in rows.items():
        other = csv_rows[q]
        for field in ("query_name", "run_status", "result_consistency", "result_fingerprint"):
            if str(row[field]) != str(other[field]):
                raise ValueError(f"{stage} Q{q}: CSV and JSON {field} mismatch")
        for field in ("row_count", "median_ms", "warmup_runs", "measured_runs"):
            if float(row[field]) != float(other[field]):
                raise ValueError(f"{stage} Q{q}: CSV and JSON {field} mismatch")
        value = float(row["median_ms"])
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{stage} Q{q}: invalid median time")
        if row["run_status"] != "PASS":
            raise ValueError(f"{stage} Q{q}: benchmark run did not pass")
    return rows, meta, {
        "benchmark_json_sha256": sha256(json_path),
        "benchmark_csv_sha256": sha256(csv_path),
        "sql_file_sha256": sql_hash,
    }


def compare(stages):
    result = []
    for q in sorted(EXPECTED_IDS):
        b, o, s = (stages[stage][q] for stage in STAGES)
        if len({r["query_name"] for r in (b, o, s)}) != 1:
            raise ValueError(f"Query name mismatch for Q{q}")
        for field in ("warmup_runs", "measured_runs"):
            if len({int(r[field]) for r in (b, o, s)}) != 1:
                raise ValueError(f"Q{q}: {field} differs across stages")
        fingerprints = [str(r["result_fingerprint"]).strip() for r in (b, o, s)]
        counts = [int(r["row_count"]) for r in (b, o, s)]
        equivalent = (
            all(r["result_consistency"] == "PASS" for r in (b, o, s))
            and len(set(counts)) == 1
            and counts[0] >= 0
            and all(fingerprints)
            and len(set(fingerprints)) == 1
        )
        baseline, optimized, summary = (float(r["median_ms"]) for r in (b, o, s))
        result.append({
            "query_id": q,
            "query_name": b["query_name"],
            "stage2_rewritten": q in REWRITTEN_IDS,
            "stage3_summary_based": q in SUMMARY_IDS,
            "baseline_median_ms": baseline,
            "optimized_median_ms": optimized,
            "summary_median_ms": summary,
            "baseline_to_summary_reduction_percent": 100 * (1 - summary / baseline),
            "baseline_to_summary_speedup": baseline / summary,
            "optimized_to_summary_reduction_percent": 100 * (1 - summary / optimized),
            "optimized_to_summary_speedup": optimized / summary,
            "baseline_row_count": counts[0],
            "optimized_row_count": counts[1],
            "summary_row_count": counts[2],
            "baseline_fingerprint": fingerprints[0],
            "optimized_fingerprint": fingerprints[1],
            "summary_fingerprint": fingerprints[2],
            "result_equivalence": "PASS" if equivalent else "FAIL",
        })
    return result


def aggregate(rows):
    if not rows:
        return None
    b, o, s = (
        sum(row[f"{stage}_median_ms"] for row in rows) for stage in STAGES
    )
    return {
        "queries": len(rows),
        "baseline_total_of_medians_ms": round(b, 3),
        "optimized_total_of_medians_ms": round(o, 3),
        "summary_total_of_medians_ms": round(s, 3),
        "baseline_to_summary_reduction_percent": round(100 * (1 - s / b), 2),
        "baseline_to_summary_speedup": round(b / s, 2),
        "optimized_to_summary_reduction_percent": round(100 * (1 - s / o), 2),
        "optimized_to_summary_speedup": round(o / s, 2),
    }


def build_summary(rows):
    failed = [r["query_id"] for r in rows if r["result_equivalence"] != "PASS"]
    targeted = [r for r in rows if r["stage3_summary_based"]]
    verified = [r for r in rows if r["result_equivalence"] == "PASS"]
    return {
        "total_queries": len(rows),
        "equivalent_queries": len(verified),
        "non_equivalent_query_ids": failed,
        "summary_based_queries": len(targeted),
        "summary_queries_improved": sum(
            r["summary_median_ms"] < r["optimized_median_ms"] for r in targeted
        ),
        "summary_query_regressions": sum(
            r["summary_median_ms"] > r["optimized_median_ms"] for r in targeted
        ),
        "all_benchmarked_queries": aggregate(rows),
        "all_equivalent_queries": aggregate(verified),
        "summary_based_queries_metrics": aggregate(targeted),
        "equivalent_summary_based_queries_metrics": aggregate(
            [r for r in targeted if r["result_equivalence"] == "PASS"]
        ),
        "queries_rewritten_in_either_stage": aggregate(
            [r for r in rows if r["stage2_rewritten"] or r["stage3_summary_based"]]
        ),
        "validation_status": "PASS" if not failed else "FAIL",
    }


def save_charts(rows, summary):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib not available; CSV and JSON reports were still generated.")
        return

    names = ["Baseline", "Query rewrite", "Summary tables"]
    colors = ["#64748b", "#2563eb", "#0d9488"]
    targeted = sorted(
        [r for r in rows if r["stage3_summary_based"]],
        key=lambda r: r["baseline_median_ms"],
        reverse=True,
    )
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [1, 1.6]})
    fig.suptitle("WorkIndex | Three-stage SQL benchmark", fontsize=15, weight="bold")
    metrics = summary["all_benchmarked_queries"]
    totals = [metrics[f"{stage}_total_of_medians_ms"] / 1000 for stage in STAGES]
    axes[0].bar(names, totals, color=colors, width=.65)
    for i, value in enumerate(totals):
        axes[0].text(i, value + max(totals) * .015, f"{value:.2f} s", ha="center", weight="bold")
    axes[0].set_ylim(0, max(totals) * 1.15)
    axes[0].set_ylabel("Sum of 14 individual medians (seconds)")
    axes[0].set_title("All benchmarked queries")
    axes[0].tick_params(axis="x", rotation=12)
    for i, row in enumerate(targeted):
        values = [row[f"{stage}_median_ms"] for stage in STAGES]
        axes[1].plot(values, [i] * 3, color="#cbd5e1", linewidth=2, zorder=1)
        for j, value in enumerate(values):
            axes[1].scatter(value, i, color=colors[j], s=55, zorder=2,
                            label=names[j] if i == 0 else None)
    axes[1].set_yticks(range(len(targeted)), [f"Q{r['query_id']} {r['query_name']}" for r in targeted])
    axes[1].set_xscale("log")
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Median execution time (ms, logarithmic scale)")
    axes[1].set_title("Five summary-based queries")
    axes[1].legend(loc="lower right", fontsize=8)
    for ax in axes:
        ax.grid(axis="y" if ax is axes[0] else "x", alpha=.18)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.text(.5, .02, f"Fingerprint equivalence: {summary['equivalent_queries']}/14. "
             "One warm-up and three measured runs per query; summed medians are not end-to-end latency.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .055, 1, .93))
    path = OUTPUT / "three_stage_query_performance.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"Chart saved: {path}")


def main():
    stage_rows, metadata, receipts = {}, {}, {}
    for stage, sql_name in STAGES.items():
        stage_rows[stage], metadata[stage], receipts[stage] = read_stage(stage, sql_name)
    for field in METADATA_FIELDS:
        if len({str(metadata[stage][field]) for stage in STAGES}) != 1:
            raise ValueError(f"Database metadata differs across benchmarks: {field}")
    rows = compare(stage_rows)
    summary = build_summary(rows)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT / "three_stage_query_comparison.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    json_path = OUTPUT / "final_performance_report.json"
    report = {
        "project": "WorkIndex",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "database_metadata": metadata,
        "input_hashes": receipts,
        "method": "Three-stage comparison of saved query medians and result fingerprints. "
                  "Timing variation for unchanged SQL is not attributed to rewriting. "
                  "Summed individual medians are not measured end-to-end latency.",
        "summary": summary,
        "queries": rows,
    }
    json_path.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    print("=" * 100)
    print("WORKINDEX | FINAL THREE-STAGE SQL PERFORMANCE COMPARISON")
    print("=" * 100)
    print(f"{'ID':>4} {'Query':<29} {'Baseline ms':>13} {'Optimized ms':>13} {'Summary ms':>12} {'Speedup':>9} {'Result':>7}")
    for r in sorted(rows, key=lambda r: r["baseline_to_summary_speedup"], reverse=True):
        print(f"{r['query_id']:>4} {r['query_name']:<29} {r['baseline_median_ms']:>13.3f} "
              f"{r['optimized_median_ms']:>13.3f} {r['summary_median_ms']:>12.3f} "
              f"{r['baseline_to_summary_speedup']:>8.2f}x {r['result_equivalence']:>7}")
    print("\nFINAL VALIDATION SUMMARY")
    for key, value in summary.items():
        if isinstance(value, dict):
            print(f"\n{key}:")
            for field, metric in value.items():
                print(f"  {field}: {metric}")
        else:
            print(f"{key}: {value}")
    print(f"\nReports saved:\n{csv_path}\n{json_path}")
    save_charts(rows, summary)
    if summary["validation_status"] != "PASS":
        print("\nFINAL VALIDATION FAILED: investigate mismatched query results.")
        return 1
    print("\nFINAL PERFORMANCE COMPARISON COMPLETED SUCCESSFULLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
