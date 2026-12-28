
import re
import json
import pandas as pd
from pathlib import Path

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[3]

RAW_PATH = ROOT_DIR / "data/raw/indian_tech_jobs_2026.csv"
CLEAN_PATH = ROOT_DIR / "data/processed/cleaned_tech_jobs.csv"
REPORT_DIR = ROOT_DIR / "data/reports"

CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

if not RAW_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {RAW_PATH}")

df = pd.read_csv(RAW_PATH, low_memory=False)

original_count = len(df)

print("=" * 65)
print("WORKINDEX")
print("DATA CLEANING AND PREPROCESSING")
print("=" * 65)

print(f"\nOriginal records: {original_count:,}")
print(f"Original columns: {len(df.columns)}")


# ==========================================
# 2. CLEAN TEXT COLUMNS
# ==========================================

print("\n[1/9] Cleaning text columns...")

text_columns = df.select_dtypes(
    include=["object", "string"]
).columns

for column in text_columns:
    df[column] = df[column].astype("string").str.strip()

placeholder_values = [
    "",
    "Not Available",
    "N/A",
    "NA",
    "None",
    "null"
]

columns_to_clean = [
    "skills_required",
    "job_description",
    "job_url",
    "posted_date_raw",
    "location",
    "primary_city"
]

for column in columns_to_clean:
    df[column] = df[column].replace(
        placeholder_values, pd.NA
    )

print("Text normalization completed.")


# ==========================================
# 3. REMOVE DUPLICATE JOB POSTINGS
# ==========================================

print("\n[2/9] Removing duplicate job postings...")

# Exclude generated job ID when checking
# otherwise identical records.
comparison_columns = [
    col for col in df.columns if col != "job_id"
]

df = df.drop_duplicates(
    subset=comparison_columns
).copy()

exact_duplicates_removed = original_count - len(df)

before_url_dedup = len(df)

# Prefer records with more available information.
df["_completeness"] = df.notna().sum(axis=1)

df = df.sort_values(
    by=["_completeness", "job_id"],
    ascending=[False, True]
)

with_url = df[df["job_url"].notna()].copy()
without_url = df[df["job_url"].isna()].copy()

with_url = with_url.drop_duplicates(
    subset=["job_url"],
    keep="first"
)

df = pd.concat(
    [with_url, without_url],
    ignore_index=True
)

df = df.drop(columns=["_completeness"])

url_duplicates_removed = before_url_dedup - len(df)

print(f"Exact duplicates removed: {exact_duplicates_removed:,}")
print(f"Repeated URLs removed: {url_duplicates_removed:,}")
print(f"Remaining records: {len(df):,}")


# ==========================================
# 4. CORRECT EXPERIENCE VALUES
# ==========================================

print("\n[3/9] Correcting experience requirements...")

# Preserve original derived values for auditing.
df["original_experience_min_yrs"] = df["experience_min_yrs"]
df["original_experience_max_yrs"] = df["experience_max_yrs"]
df["original_is_fresher_friendly"] = df["is_fresher_friendly"]


def parse_experience(value):

    if pd.isna(value):
        return None, None

    text = str(value).strip().lower()

    # Examples: 0-2 Yrs, 10-15 Yrs
    range_match = re.fullmatch(
        r"(\d+)\s*[-–]\s*(\d+)\s*(?:yrs?|years?)",
        text
    )

    if range_match:
        minimum = int(range_match.group(1))
        maximum = int(range_match.group(2))

        if minimum <= maximum:
            return minimum, maximum

    # Examples: 0 Yrs, 2 Yrs
    single_match = re.fullmatch(
        r"(\d+)\s*(?:yrs?|years?)",
        text
    )

    if single_match:
        years = int(single_match.group(1))
        return years, years

    # Dates and internship durations are not
    # professional experience requirements.
    return None, None


parsed_experience = df["experience_raw"].apply(
    parse_experience
)

df["experience_min_yrs"] = pd.array(
    parsed_experience.map(lambda x: x[0]),
    dtype="Float64"
)

df["experience_max_yrs"] = pd.array(
    parsed_experience.map(lambda x: x[1]),
    dtype="Float64"
)

df["experience_known"] = (
    df["experience_min_yrs"].notna()
    & df["experience_max_yrs"].notna()
)

experience_changed = (
    df["experience_known"]
    & (
        (df["experience_min_yrs"]
         != df["original_experience_min_yrs"])
        |
        (df["experience_max_yrs"]
         != df["original_experience_max_yrs"])
    )
).fillna(False).sum()

print(f"Corrected experience records: {experience_changed:,}")
print(
    f"Unknown experience records: "
    f"{(~df['experience_known']).sum():,}"
)


# ==========================================
# 5. RECALCULATE FRESHER ELIGIBILITY
# ==========================================

print("\n[4/9] Recalculating fresher eligibility...")


def classify_experience(years):

    if pd.isna(years):
        return "Unknown"

    if years == 0:
        return "Fresher"

    if years <= 2:
        return "Junior (1-2 Yrs)"

    if years <= 5:
        return "Mid (3-5 Yrs)"

    if years <= 8:
        return "Senior (6-8 Yrs)"

    return "Experienced (9+ Yrs)"


df["experience_tier"] = df[
    "experience_min_yrs"
].apply(classify_experience)

# Strict definition: a fresher has zero
# years of required professional experience.
# Unknown requirements remain unknown.

df["is_fresher_friendly"] = (
    df["experience_min_yrs"] == 0
).astype("boolean")

df["is_early_career"] = (
    df["experience_min_yrs"] <= 2
).astype("boolean")

df["is_senior"] = (
    df["experience_min_yrs"] >= 6
).astype("boolean")

df["fresher_eligibility"] = df[
    "is_fresher_friendly"
].map({
    True: "Eligible",
    False: "Experience Required"
}).fillna("Unknown")

print(
    f"Fresher-eligible postings: "
    f"{df['is_fresher_friendly'].sum():,}"
)

print(
    f"Early-career postings: "
    f"{df['is_early_career'].sum():,}"
)


# ==========================================
# 6. VALIDATE SALARY INFORMATION
# ==========================================

print("\n[5/9] Validating salary information...")

df["original_salary_disclosed"] = df["salary_disclosed"]

salary_text = (
    df["salary_raw"]
    .astype("string")
    .str.strip()
    .str.lower()
)

# Only explicitly annual lakh-denominated
# salary ranges are accepted for LPA analysis.

salary_pattern = (
    r"(\d+(?:\.\d+)?)\s*[-–]\s*"
    r"(\d+(?:\.\d+)?)\s*"
    r"(?:lacs?|lakhs?)\s*(?:pa|p\.a\.)"
)

salary_ranges = salary_text.str.fullmatch(
    salary_pattern,
    na=False
)

salary_parts = salary_text.str.extract(
    salary_pattern
)

minimum_salary = pd.to_numeric(
    salary_parts[0], errors="coerce"
)

maximum_salary = pd.to_numeric(
    salary_parts[1], errors="coerce"
)

valid_salary = (
    salary_ranges
    & minimum_salary.gt(0)
    & maximum_salary.ge(minimum_salary)
).fillna(False)

unpaid_salary = salary_text.eq("unpaid").fillna(False)

undisclosed_salary = salary_text.eq(
    "not disclosed"
).fillna(False)

df["salary_status"] = "Other / Unparsed"
df.loc[undisclosed_salary, "salary_status"] = "Undisclosed"
df.loc[unpaid_salary, "salary_status"] = "Unpaid"
df.loc[valid_salary, "salary_status"] = "Valid Annual Range"

df["salary_min_lpa"] = minimum_salary.where(valid_salary)
df["salary_max_lpa"] = maximum_salary.where(valid_salary)

df["salary_midpoint_lpa"] = (
    df["salary_min_lpa"] + df["salary_max_lpa"]
) / 2

df["salary_valid"] = valid_salary


def classify_salary(row):

    if not row["salary_valid"]:
        return row["salary_status"]

    salary = row["salary_midpoint_lpa"]

    if salary < 3:
        return "Below 3 LPA"

    if salary < 6:
        return "3-6 LPA"

    if salary < 12:
        return "6-12 LPA"

    if salary < 20:
        return "12-20 LPA"

    return "20+ LPA"


df["salary_tier"] = df.apply(
    classify_salary,
    axis=1
)

print(df["salary_status"].value_counts().to_string())


# ==========================================
# 7. STANDARDIZE CITY NAMES
# ==========================================

print("\n[6/9] Standardizing locations...")

city_mapping = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "calcutta": "Kolkata",
    "poona": "Pune",
    "new delhi": "Delhi",
    "mumbai suburban": "Mumbai"
}


def normalize_city(value):

    if pd.isna(value):
        return pd.NA

    city = str(value).strip()

    # Example: Pune(Baner) -> Pune
    city = re.sub(
        r"\s*\([^)]*\)",
        "",
        city
    ).strip()

    return city_mapping.get(
        city.lower(),
        city.title()
    )


df["original_primary_city"] = df["primary_city"]

df["primary_city"] = df[
    "primary_city"
].apply(normalize_city)

print(
    f"Normalized location labels: "
    f"{df['primary_city'].nunique():,}"
)


# ==========================================
# 8. STANDARDIZE SKILLS
# ==========================================

print("\n[7/9] Standardizing technical skills...")

skill_mapping = {
    "python": "Python",
    "sql": "SQL",
    "mysql": "MySQL",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
    "excel": "Excel",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "data analysis": "Data Analysis",
    "data analytics": "Data Analytics",
    "data visualization": "Data Visualization",
    "tableau": "Tableau",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "aws": "AWS",
    "azure": "Azure",
    "nlp": "NLP",
    "etl": "ETL"
}


def normalize_skills(value):

    if pd.isna(value):
        return pd.NA

    skills = []

    for skill in str(value).split(","):

        skill = skill.strip()

        if not skill:
            continue

        normalized = skill_mapping.get(
            skill.lower(),
            skill.lower()
        )

        if normalized not in skills:
            skills.append(normalized)

    return ", ".join(skills) if skills else pd.NA


df["skills_normalized"] = df[
    "skills_required"
].apply(normalize_skills)

df["skills_known"] = df[
    "skills_normalized"
].notna()

df["skills_count"] = df[
    "skills_normalized"
].apply(
    lambda value: len(value.split(","))
    if pd.notna(value)
    else pd.NA
).astype("Int64")

print("Skill normalization completed.")


# ==========================================
# 9. DATE VALIDATION
# ==========================================

print("\n[8/9] Validating date information...")

df["scraped_at"] = pd.to_datetime(
    df["scraped_at"],
    errors="coerce"
)

# Do not treat the dataset as live data.
# Preserve the recorded scrape date.

print(f"Earliest scrape date: {df['scraped_at'].min()}")
print(f"Latest scrape date: {df['scraped_at'].max()}")


# ==========================================
# 10. FINAL VALIDATION AND EXPORT
# ==========================================

print("\n[9/9] Validating and exporting dataset...")

df = df.sort_values("job_id").reset_index(drop=True)

assert df["job_id"].is_unique, "Duplicate job IDs found"

assert not df["job_url"].dropna().duplicated().any(), (
    "Duplicate job URLs found"
)

assert (
    df.loc[df["salary_valid"], "salary_min_lpa"] > 0
).all(), "Invalid salary values found"

known_exp = df[df["experience_known"]]

assert (
    known_exp["experience_min_yrs"]
    <= known_exp["experience_max_yrs"]
).all(), "Invalid experience ranges found"

df.to_csv(
    CLEAN_PATH,
    index=False,
    encoding="utf-8-sig"
)

summary = {
    "original_records": int(original_count),
    "cleaned_records": int(len(df)),
    "total_removed": int(original_count - len(df)),
    "exact_duplicates_removed": int(exact_duplicates_removed),
    "url_duplicates_removed": int(url_duplicates_removed),
    "experience_records_corrected": int(experience_changed),
    "unknown_experience_records": int(
        (~df["experience_known"]).sum()
    ),
    "fresher_eligible_records": int(
        df["is_fresher_friendly"].sum()
    ),
    "early_career_records": int(
        df["is_early_career"].sum()
    ),
    "valid_salary_records": int(df["salary_valid"].sum()),
    "unpaid_records": int(
        df["salary_status"].eq("Unpaid").sum()
    ),
    "undisclosed_salary_records": int(
        df["salary_status"].eq("Undisclosed").sum()
    ),
    "missing_skill_records": int(
        (~df["skills_known"]).sum()
    ),
    "unique_company_names": int(
        df["company_name"].nunique()
    ),
    "role_categories": int(
        df["role_category"].nunique()
    ),
    "cleaned_columns": int(len(df.columns))
}

with open(
    REPORT_DIR / "cleaning_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)

quality_report = pd.DataFrame({
    "Column": df.columns,
    "Data_Type": df.dtypes.astype(str).values,
    "Missing_Count": df.isna().sum().values,
    "Missing_Percentage": (
        df.isna().mean().values * 100
    ).round(2),
    "Unique_Values": df.nunique().values
})

quality_report.to_csv(
    REPORT_DIR / "cleaned_data_quality_report.csv",
    index=False
)

print("\n" + "=" * 65)
print("FINAL CLEANING SUMMARY")
print("=" * 65)

for key, value in summary.items():
    label = key.replace("_", " ").title()
    print(f"{label:<35}: {value:,}")

print(f"\nCleaned dataset: {CLEAN_PATH}")
print(f"Reports directory: {REPORT_DIR}")

print("\nDATA CLEANING COMPLETED SUCCESSFULLY")
print("=" * 65)
