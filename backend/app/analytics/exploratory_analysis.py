
import json
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

DATA_PATH = (
    ROOT_DIR / "data/processed/cleaned_tech_jobs.csv"
)

EDA_DIR = ROOT_DIR / "data/reports/eda"
CHART_DIR = ROOT_DIR / "data/reports/charts"

EDA_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH, low_memory=False)

sns.set_theme(style="whitegrid")

TOTAL_JOBS = len(df)

print("=" * 65)
print("WORKINDEX")
print("EXPLORATORY DATA ANALYSIS")
print("=" * 65)

print(f"\nTotal job postings: {TOTAL_JOBS:,}")


# ==========================================
# 2. PREPARE ANALYTICAL SUBSETS
# ==========================================

freshers = df[
    df["is_fresher_friendly"].eq(True)
].copy()

early_career = df[
    df["is_early_career"].eq(True)
].copy()

salary_data = df[
    df["salary_valid"].eq(True)
    & df["salary_midpoint_lpa"].notna()
].copy()

experienced = df[
    df["experience_min_yrs"] > 2
].copy()

known_experience = df[
    df["experience_known"].eq(True)
].copy()


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def save_report(data, filename):

    data.to_csv(
        EDA_DIR / filename,
        index=False
    )

    print(f"Report generated: {filename}")


def bar_chart(data, x, y, title, filename):

    if data.empty:
        print(f"Chart skipped: {filename}")
        return

    fig, ax = plt.subplots(figsize=(12, 7))

    sns.barplot(
        data=data,
        x=x,
        y=y,
        color="#527CA8",
        ax=ax
    )

    ax.set_title(
        title,
        fontsize=16,
        fontweight="bold",
        pad=20
    )

    ax.set_xlabel(x.replace("_", " ").title())
    ax.set_ylabel(y.replace("_", " ").title())

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.0f",
            padding=4
        )

    ax.margins(x=0.15)

    sns.despine()

    plt.tight_layout()

    plt.savefig(
        CHART_DIR / filename,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Chart generated: {filename}")


# ==========================================
# 4. OVERALL BUSINESS KPIs
# ==========================================

print("\n[1/10] Calculating business KPIs...")

kpis = {
    "total_job_postings": int(TOTAL_JOBS),

    "unique_company_names": int(
        df["company_name"].nunique()
    ),

    "role_categories": int(
        df["role_category"].nunique()
    ),

    "fresher_eligible_jobs": int(len(freshers)),

    "fresher_percentage": round(
        len(freshers) / TOTAL_JOBS * 100, 2
    ),

    "early_career_jobs": int(len(early_career)),

    "early_career_percentage": round(
        len(early_career) / TOTAL_JOBS * 100, 2
    ),

    "unknown_experience_jobs": int(
        TOTAL_JOBS - len(known_experience)
    ),

    "valid_salary_jobs": int(len(salary_data)),

    "valid_salary_percentage": round(
        len(salary_data) / TOTAL_JOBS * 100, 2
    ),

    "median_salary_lpa": (
        round(
            float(
                salary_data["salary_midpoint_lpa"].median()
            ), 2
        )
        if not salary_data.empty else None
    ),

    "average_salary_lpa": (
        round(
            float(
                salary_data["salary_midpoint_lpa"].mean()
            ), 2
        )
        if not salary_data.empty else None
    ),

    "remote_jobs": int(
        df["work_mode"].eq("Remote").sum()
    ),

    "hybrid_jobs": int(
        df["work_mode"].eq("Hybrid").sum()
    ),

    "onsite_jobs": int(
        df["work_mode"].eq("On-site").sum()
    ),

    "dataset_snapshot": str(
        df["scraped_at"].max()
    )
}

with open(
    EDA_DIR / "dashboard_kpis.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(kpis, file, indent=4)

for key, value in kpis.items():
    print(f"{key}: {value}")


# ==========================================
# 5. ROLE DEMAND ANALYSIS
# ==========================================

print("\n[2/10] Analyzing role demand...")

role_analysis = (
    df.groupby("role_category")
    .size()
    .reset_index(name="job_count")
    .sort_values("job_count", ascending=False)
)

role_analysis["market_share"] = (
    role_analysis["job_count"]
    / TOTAL_JOBS * 100
).round(2)

save_report(
    role_analysis,
    "role_demand.csv"
)

bar_chart(
    role_analysis,
    "job_count",
    "role_category",
    "Job Demand by Role",
    "role_demand.png"
)


# ==========================================
# 6. FRESHER OPPORTUNITY ANALYSIS
# ==========================================

print("\n[3/10] Analyzing fresher opportunities...")

fresher_by_role = (
    freshers.groupby("role_category")
    .size()
    .reset_index(name="fresher_jobs")
)

fresher_analysis = role_analysis.merge(
    fresher_by_role,
    on="role_category",
    how="left"
)

fresher_analysis["fresher_jobs"] = (
    fresher_analysis["fresher_jobs"]
    .fillna(0)
    .astype(int)
)

fresher_analysis["fresher_percentage"] = (
    fresher_analysis["fresher_jobs"]
    / fresher_analysis["job_count"] * 100
).round(2)

fresher_analysis = fresher_analysis.sort_values(
    "fresher_jobs",
    ascending=False
)

save_report(
    fresher_analysis,
    "fresher_opportunities.csv"
)

bar_chart(
    fresher_analysis,
    "fresher_jobs",
    "role_category",
    "Fresher Opportunities by Role",
    "fresher_opportunities.png"
)


# ==========================================
# 7. SKILL DEMAND ANALYSIS
# ==========================================

print("\n[4/10] Analyzing skill demand...")


def extract_skills(dataset):

    skills = dataset[
        ["job_id", "skills_normalized"]
    ].dropna().copy()

    skills["skill"] = (
        skills["skills_normalized"]
        .str.split(",")
    )

    skills = skills.explode("skill")

    skills["skill"] = (
        skills["skill"]
        .str.strip()
    )

    skills = skills[
        skills["skill"].ne("")
    ]

    skills = skills.drop_duplicates(
        subset=["job_id", "skill"]
    )

    result = (
        skills.groupby("skill")
        .size()
        .reset_index(name="job_count")
        .sort_values("job_count", ascending=False)
    )

    result["demand_percentage"] = (
        result["job_count"]
        / max(len(dataset), 1) * 100
    ).round(2)

    return result


overall_skills = extract_skills(df)

fresher_skills = extract_skills(freshers)

experienced_skills = extract_skills(experienced)

save_report(
    overall_skills,
    "overall_skill_demand.csv"
)

save_report(
    fresher_skills,
    "fresher_skill_demand.csv"
)

save_report(
    experienced_skills,
    "experienced_skill_demand.csv"
)

bar_chart(
    overall_skills.head(15),
    "job_count",
    "skill",
    "Top 15 In-Demand Skills",
    "top_skills.png"
)

bar_chart(
    fresher_skills.head(15),
    "job_count",
    "skill",
    "Top 15 Skills for Freshers",
    "fresher_skills.png"
)


# ==========================================
# 8. SALARY BENCHMARK ANALYSIS
# ==========================================

print("\n[5/10] Analyzing salary benchmarks...")

salary_by_role = (
    salary_data.groupby("role_category")
    .agg(
        salary_samples=("job_id", "count"),
        average_salary_lpa=(
            "salary_midpoint_lpa", "mean"
        ),
        median_salary_lpa=(
            "salary_midpoint_lpa", "median"
        ),
        lower_quartile_lpa=(
            "salary_midpoint_lpa",
            lambda x: x.quantile(0.25)
        ),
        upper_quartile_lpa=(
            "salary_midpoint_lpa",
            lambda x: x.quantile(0.75)
        )
    )
    .reset_index()
    .round(2)
    .sort_values(
        "median_salary_lpa",
        ascending=False
    )
)

save_report(
    salary_by_role,
    "salary_by_role.csv"
)

# Minimum 30 salary observations for chart.
salary_chart_data = salary_by_role[
    salary_by_role["salary_samples"] >= 30
]

if not salary_chart_data.empty:

    fig, ax = plt.subplots(figsize=(12, 7))

    sns.barplot(
        data=salary_chart_data,
        x="median_salary_lpa",
        y="role_category",
        color="#527CA8",
        ax=ax
    )

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.2f",
            padding=4
        )

    ax.set_title(
        "Median Advertised Salary by Role",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Median Salary Midpoint (LPA)")
    ax.set_ylabel("Job Role")
    ax.margins(x=0.15)

    plt.tight_layout()

    plt.savefig(
        CHART_DIR / "salary_by_role.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)


# ==========================================
# 9. LOCATION ANALYSIS
# ==========================================

print("\n[6/10] Analyzing job locations...")

location_analysis = (
    df.groupby("primary_city")
    .size()
    .reset_index(name="job_count")
    .sort_values("job_count", ascending=False)
)

fresher_locations = (
    freshers.groupby("primary_city")
    .size()
    .reset_index(name="fresher_jobs")
    .sort_values("fresher_jobs", ascending=False)
)

save_report(
    location_analysis,
    "location_demand.csv"
)

save_report(
    fresher_locations,
    "fresher_locations.csv"
)

bar_chart(
    location_analysis.head(10),
    "job_count",
    "primary_city",
    "Top 10 Job Locations",
    "top_locations.png"
)

bar_chart(
    fresher_locations.head(10),
    "fresher_jobs",
    "primary_city",
    "Top 10 Locations for Freshers",
    "fresher_locations.png"
)


# ==========================================
# 10. COMPANY ANALYSIS
# ==========================================

print("\n[7/10] Analyzing companies...")

company_analysis = (
    df.groupby("company_name")
    .size()
    .reset_index(name="job_count")
    .sort_values("job_count", ascending=False)
)

fresher_companies = (
    freshers.groupby("company_name")
    .size()
    .reset_index(name="fresher_jobs")
    .sort_values("fresher_jobs", ascending=False)
)

save_report(
    company_analysis,
    "company_job_demand.csv"
)

save_report(
    fresher_companies,
    "fresher_companies.csv"
)

bar_chart(
    company_analysis.head(10),
    "job_count",
    "company_name",
    "Top Companies by Advertised Jobs",
    "top_companies.png"
)


# ==========================================
# 11. EXPERIENCE ANALYSIS
# ==========================================

print("\n[8/10] Analyzing experience requirements...")

experience_analysis = (
    df.groupby("experience_tier")
    .size()
    .reset_index(name="job_count")
    .sort_values("job_count", ascending=False)
)

experience_analysis["percentage"] = (
    experience_analysis["job_count"]
    / TOTAL_JOBS * 100
).round(2)

save_report(
    experience_analysis,
    "experience_distribution.csv"
)

bar_chart(
    experience_analysis,
    "job_count",
    "experience_tier",
    "Experience Requirements",
    "experience_distribution.png"
)


# ==========================================
# 12. WORK MODE ANALYSIS
# ==========================================

print("\n[9/10] Analyzing work modes...")

work_mode_analysis = (
    df.groupby("work_mode")
    .size()
    .reset_index(name="job_count")
    .sort_values("job_count", ascending=False)
)

work_mode_analysis["percentage"] = (
    work_mode_analysis["job_count"]
    / TOTAL_JOBS * 100
).round(2)

save_report(
    work_mode_analysis,
    "work_mode_distribution.csv"
)

bar_chart(
    work_mode_analysis,
    "job_count",
    "work_mode",
    "Work Mode Distribution",
    "work_mode_distribution.png"
)


# ==========================================
# 13. SALARY TRANSPARENCY
# ==========================================

print("\n[10/10] Analyzing salary transparency...")

salary_transparency = (
    df.groupby("role_category")
    .agg(
        total_jobs=("job_id", "count"),
        valid_salary_jobs=("salary_valid", "sum")
    )
    .reset_index()
)

salary_transparency["valid_salary_percentage"] = (
    salary_transparency["valid_salary_jobs"]
    / salary_transparency["total_jobs"] * 100
).round(2)

save_report(
    salary_transparency,
    "salary_transparency.csv"
)


# ==========================================
# 14. FINAL VALIDATION
# ==========================================

assert role_analysis["job_count"].sum() == TOTAL_JOBS

assert (
    fresher_analysis["fresher_jobs"].sum()
    == len(freshers)
)

assert (
    experience_analysis["job_count"].sum()
    == TOTAL_JOBS
)

print("\n" + "=" * 65)
print("EXPLORATORY DATA ANALYSIS COMPLETED")
print("=" * 65)

print(f"\nTotal job postings: {TOTAL_JOBS:,}")
print(f"Fresher opportunities: {len(freshers):,}")
print(f"Valid salary records: {len(salary_data):,}")

print(f"\nEDA reports saved to: {EDA_DIR}")
print(f"Charts saved to: {CHART_DIR}")

print("=" * 65)
