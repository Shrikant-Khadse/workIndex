from pydantic import BaseModel
from typing import Literal
from pydantic import Field
from app.schemas.filters import JobFilters

class SalaryStatusItem(BaseModel):
    status: str
    job_count: int
    percentage: float | None


class SalaryBandItem(BaseModel):
    band_id: int
    label: str
    minimum_lpa: float | None
    maximum_lpa: float | None
    job_count: int
    percentage: float | None


class SalaryOverviewResponse(BaseModel):
    total_jobs: int

    valid_salary_jobs: int
    jobs_without_valid_salary: int
    salary_coverage_percentage: float | None

    average_salary_lpa: float | None
    median_salary_lpa: float | None
    minimum_salary_lpa: float | None
    maximum_salary_lpa: float | None

    salary_status_distribution: list[SalaryStatusItem]
    salary_band_distribution: list[SalaryBandItem]
    
class SalaryComparisonFilters(JobFilters):

    group_by: Literal[
        "role",
        "location",
        "work_mode"
    ] = "role"

    sort_by: Literal[
        "median",
        "average",
        "coverage",
        "demand"
    ] = "median"

    min_salary_samples: int = Field(
        default=10,
        ge=1,
        le=10000
    )


class SalaryComparisonItem(BaseModel):

    group_key: str
    group_label: str

    total_jobs: int
    valid_salary_jobs: int

    salary_coverage_percentage: float | None

    meets_minimum_sample: bool

    average_salary_lpa: float | None
    median_salary_lpa: float | None

    minimum_salary_lpa: float | None
    maximum_salary_lpa: float | None

    q1_salary_lpa: float | None
    q3_salary_lpa: float | None


class SalaryComparisonResponse(BaseModel):

    total_jobs: int
    total_groups: int

    groups_meeting_minimum_sample: int

    group_by: str
    sort_by: str

    min_salary_samples: int

    items: list[SalaryComparisonItem]
    
    
    