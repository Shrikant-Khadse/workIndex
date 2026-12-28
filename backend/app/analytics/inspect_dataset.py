
import pandas as pd
from pathlib import Path

# Project paths
ROOT_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    ROOT_DIR / "data" / "raw" / "indian_tech_jobs_2026.csv"
)

REPORT_DIR = ROOT_DIR / "data" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Check dataset availability
if not DATASET_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATASET_PATH}"
    )

# Load dataset
df = pd.read_csv(DATASET_PATH, low_memory=False)

print("=" * 70)
print("WORKINDEX")
print("DATASET INSPECTION REPORT")
print("=" * 70)

# 1. Dataset overview
print("\n1. DATASET OVERVIEW")
print("-" * 70)

print(f"Total Records : {df.shape[0]:,}")
print(f"Total Columns : {df.shape[1]}")
print(f"Dataset Size  : {DATASET_PATH.stat().st_size / 1_000_000:.2f} MB")

# 2. Column names
print("\n2. COLUMN NAMES")
print("-" * 70)

for index, column in enumerate(df.columns, start=1):
    print(f"{index}. {column}")

# 3. First five records
print("\n3. FIRST FIVE RECORDS")
print("-" * 70)

print(df.head().to_string())

# 4. Data types
print("\n4. DATA TYPES")
print("-" * 70)

print(df.dtypes.to_string())

# 5. Missing values
print("\n5. MISSING VALUES")
print("-" * 70)

missing_report = pd.DataFrame({
    "Column": df.columns,
    "Missing_Count": df.isnull().sum().values,
    "Missing_Percentage": (
        df.isnull().mean().values * 100
    ).round(2)
})

missing_report = missing_report.sort_values(
    by="Missing_Count",
    ascending=False
)

print(missing_report.to_string(index=False))

# 6. Duplicate records
print("\n6. DUPLICATE RECORDS")
print("-" * 70)

duplicate_count = df.duplicated().sum()

print(f"Duplicate Rows : {duplicate_count:,}")
print(
    f"Duplicate Percentage : "
    f"{df.duplicated().mean() * 100:.2f}%"
)

# 7. Unique values
print("\n7. UNIQUE VALUES")
print("-" * 70)

unique_report = pd.DataFrame({
    "Column": df.columns,
    "Unique_Values": df.nunique().values
})

print(unique_report.to_string(index=False))

# 8. Statistical summary
print("\n8. STATISTICAL SUMMARY")
print("-" * 70)

print(df.describe(include="all").transpose().to_string())

# 9. Column-level data quality report
quality_report = pd.DataFrame({
    "Column": df.columns,
    "Data_Type": df.dtypes.astype(str).values,
    "Total_Records": len(df),
    "Non_Null_Count": df.notnull().sum().values,
    "Missing_Count": df.isnull().sum().values,
    "Missing_Percentage": (
        df.isnull().mean().values * 100
    ).round(2),
    "Unique_Values": df.nunique().values
})

# 10. Export inspection reports
quality_report.to_csv(
    REPORT_DIR / "data_quality_report.csv",
    index=False
)

missing_report.to_csv(
    REPORT_DIR / "missing_values_report.csv",
    index=False
)

unique_report.to_csv(
    REPORT_DIR / "unique_values_report.csv",
    index=False
)

print("\n9. REPORT GENERATION")
print("-" * 70)

print("Data quality report generated.")
print("Missing values report generated.")
print("Unique values report generated.")

print(f"\nReports saved to: {REPORT_DIR}")

print("\n" + "=" * 70)
print("DATASET INSPECTION COMPLETED SUCCESSFULLY")
print("=" * 70)
