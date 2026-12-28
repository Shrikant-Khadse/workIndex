"""Compare FresherHire's original and rewritten SQL benchmark reports."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PERFORMANCE = PROJECT_ROOT / "data" / "reports" / "performance"
BASELINE = PERFORMANCE / "baseline" / "baseline_benchmark.csv"
OPTIMIZED = PERFORMANCE / "optimized" / "optimized_benchmark.csv"
OUTPUT = PERFORMANCE / "comparison"
EXPECTED_IDS = {10, 19, 34, 37, 60, 71, 84, 88, 90, 91, 92, 93, 100, 102}
REWRITTEN_IDS = {34, 37, 60, 71, 84, 90, 91, 92, 93, 100}
REQUIRED_FIELDS = {
    "query_id", "query_name", "median_ms", "row_count",
    "result_consistency", "result_fingerprint", "warmup_runs",
    "measured_runs", "run_status",
}


def read_benchmark(path: Path) -> dict[int, dict[str, str]]:
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_FIELDS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns in {path.name}: {sorted(missing)}")
        for row in reader:
            query_id = int(row["query_id"])
            if query_id in rows:
                raise ValueError(f"Duplicate query ID {query_id} in {path.name}")
            rows[query_id] = row
    if set(rows) != EXPECTED_IDS:
        raise ValueError(
            f"{path.name}: missing IDs {sorted(EXPECTED_IDS - rows.keys())}; "
            f"unexpected IDs {sorted(rows.keys() - EXPECTED_IDS)}"
        )
    return rows


def median_ms(row: dict[str, str]) -> float:
    value = float(row["median_ms"])
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Invalid median time: query {row['query_id']}: {value}")
    return value


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(baseline: dict, optimized: dict) -> list[dict]:
    results = []
    for query_id in sorted(EXPECTED_IDS):
        before, after = baseline[query_id], optimized[query_id]
        if before["query_name"] != after["query_name"]:
            raise ValueError(f"Query name mismatch for query {query_id}")
        for field in ("warmup_runs", "measured_runs"):
            if int(float(before[field])) != int(float(after[field])):
                raise ValueError(f"{field} mismatch for query {query_id}")
        baseline_ms, optimized_ms = median_ms(before), median_ms(after)
        baseline_count = int(float(before["row_count"]))
        optimized_count = int(float(after["row_count"]))
        before_fp = before["result_fingerprint"].strip()
        after_fp = after["result_fingerprint"].strip()
        consistency_pass = (
            before["result_consistency"].strip().upper() == "PASS"
            and after["result_consistency"].strip().upper() == "PASS"
        )
        equivalent = (
            consistency_pass and baseline_count == optimized_count
            and baseline_count >= 0 and bool(before_fp)
            and before_fp == after_fp
        )
        delta = baseline_ms - optimized_ms
        rewritten = query_id in REWRITTEN_IDS
        results.append({
            "query_id": query_id,
            "query_name": before["query_name"],
            "query_version": "Rewritten" if rewritten else "Unchanged",
            "baseline_median_ms": baseline_ms,
            "optimized_median_ms": optimized_ms,
            "time_saved_ms": delta,
            "improvement_percent": 100 * delta / baseline_ms,
            "speedup_factor": baseline_ms / optimized_ms,
            "baseline_row_count": baseline_count,
            "optimized_row_count": optimized_count,
            "baseline_run_status": before["run_status"],
            "optimized_run_status": after["run_status"],
            "baseline_result_consistency": before["result_consistency"],
            "optimized_result_consistency": after["result_consistency"],
            "baseline_fingerprint": before_fp,
            "optimized_fingerprint": after_fp,
            "result_equivalence": "PASS" if equivalent else "FAIL",
            "performance_status": (
                ("Improved" if delta > 0 else "Regression" if delta < 0 else "No change")
                if rewritten else "Unchanged SQL (control)"
            ),
        })
    return results


def summarize(rows: list[dict]) -> dict:
    rewritten = [r for r in rows if r["query_version"] == "Rewritten"]
    passed = [r for r in rewritten if r["result_equivalence"] == "PASS"]
    before_total = sum(r["baseline_median_ms"] for r in rewritten)
    after_total = sum(r["optimized_median_ms"] for r in rewritten)
    verified_before = sum(r["baseline_median_ms"] for r in passed)
    verified_after = sum(r["optimized_median_ms"] for r in passed)
    failed = [r["query_id"] for r in rows if r["result_equivalence"] != "PASS"]
    return {
        "total_queries": len(rows),
        "rewritten_queries": len(rewritten),
        "unchanged_queries": len(rows) - len(rewritten),
        "equivalent_queries": len(rows) - len(failed),
        "non_equivalent_queries": failed,
        "rewritten_improved": sum(r["time_saved_ms"] > 0 for r in rewritten),
        "rewritten_regressions": sum(r["time_saved_ms"] < 0 for r in rewritten),
        "equivalent_rewritten_queries": len(passed),
        "rewritten_baseline_total_of_medians_ms": round(before_total, 3),
        "rewritten_optimized_total_of_medians_ms": round(after_total, 3),
        "rewritten_reduction_percent": round(100 * (1 - after_total / before_total), 2),
        "rewritten_aggregate_speedup": round(before_total / after_total, 2),
        "verified_rewritten_reduction_percent": (
            round(100 * (1 - verified_after / verified_before), 2)
            if verified_before else None
        ),
        "verified_rewritten_aggregate_speedup": (
            round(verified_before / verified_after, 2) if verified_after else None
        ),
        "validation_status": "PASS" if not failed else "FAIL",
    }


def write_reports(rows: list[dict], summary: dict) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT / "query_comparison.csv"
    json_path = OUTPUT / "query_comparison_report.json"
    fields = list(rows[0])
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: round(value, 4) if isinstance(value, float) else value
                for key, value in row.items()
            })
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_csv": str(BASELINE),
        "baseline_csv_sha256": sha256(BASELINE),
        "optimized_csv": str(OPTIMIZED),
        "optimized_csv_sha256": sha256(OPTIMIZED),
        "method": "Comparison of median timings and existing result fingerprints. "
                  "Combined speedup uses sums of individual query medians, not measured end-to-end latency.",
        "summary": summary,
        "queries": rows,
    }
    json_path.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    print(f"\nReports saved:\n{csv_path}\n{json_path}")


def main() -> int:
    print("=" * 85)
    print("WORKINDEX | SQL PERFORMANCE COMPARISON")
    print("=" * 85)
    rows = compare(read_benchmark(BASELINE), read_benchmark(OPTIMIZED))
    summary = summarize(rows)
    print(f"{'ID':>4} {'Query':<29} {'Before ms':>10} {'After ms':>10} {'Gain %':>8} {'X':>7} {'Result':>7}")
    for row in sorted(rows, key=lambda r: r["improvement_percent"], reverse=True):
        print(
            f"{row['query_id']:>4} {row['query_name']:<29} "
            f"{row['baseline_median_ms']:>10.2f} {row['optimized_median_ms']:>10.2f} "
            f"{row['improvement_percent']:>8.2f} {row['speedup_factor']:>7.2f} "
            f"{row['result_equivalence']:>7}"
        )
    print("\nPERFORMANCE AND VALIDATION SUMMARY")
    for key, value in summary.items():
        print(f"{key}: {value}")
    write_reports(rows, summary)
    if summary["validation_status"] != "PASS":
        print("\nVALIDATION FAILED: investigate non-equivalent queries before using rewritten SQL.")
        return 1
    print("\nCOMPARISON COMPLETED SUCCESSFULLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
