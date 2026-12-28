from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class CompanyFilters(JobFilters):

    search: str | None = Field(
        default=None,
        max_length=150
    )

    sort_by: Literal[
        "demand",
        "fresher_jobs",
        "fresher_percentage",
        "average_salary",
        "median_salary",
        "salary_coverage"
    ] = "demand"

    min_jobs: int = Field(
        default=1,
        ge=1,
        le=1000000
    )

    min_salary_samples: int = Field(
        default=10,
        ge=1,
        le=10000
    )

    page: int = Field(
        default=1,
        ge=1,
        le=100000
    )

    page_size: int = Field(
        default=25,
        ge=1,
        le=100
    )


class CompanyItem(BaseModel):

    company_id: int
    company_name: str

    company_rank: int

    total_jobs: int

    role_categories: int
    locations: int

    fresher_jobs: int
    early_career_jobs: int
    unknown_experience_jobs: int

    valid_salary_jobs: int

    meets_minimum_salary_sample: bool

    average_salary_lpa: float | None
    median_salary_lpa: float | None

    remote_jobs: int
    hybrid_jobs: int
    onsite_jobs: int

    market_share_percentage: float | None

    fresher_percentage: float | None
    early_career_percentage: float | None

    salary_coverage_percentage: float | None


class CompanyOverviewResponse(BaseModel):

    total_jobs: int

    total_company_labels: int
    qualifying_company_labels: int
    qualifying_jobs: int

    total_fresher_jobs: int

    search: str | None
    sort_by: str

    min_jobs: int
    min_salary_samples: int

    page: int
    page_size: int
    total_pages: int
    has_more: bool

    companies: list[CompanyItem]
class CompanyProfileFilters(JobFilters):

    company_id: int = Field(gt=0)

    top_n: int = Field(
        default=10,
        ge=1,
        le=25
    )

    min_salary_samples: int = Field(
        default=10,
        ge=1,
        le=10000
    )


class CompanyRoleItem(BaseModel):

    role_id: int
    role_name: str

    role_rank: int

    job_count: int
    fresher_jobs: int

    share_percentage: float


class CompanyLocationItem(BaseModel):

    location_id: int | None
    city_name: str

    location_rank: int

    job_count: int
    fresher_jobs: int

    share_percentage: float


class CompanySkillItem(BaseModel):

    skill_id: int
    skill_name: str

    skill_rank: int

    jobs_requiring_skill: int
    fresher_jobs: int

    demand_percentage: float


class CompanyProfileResponse(BaseModel):

    company_id: int
    company_name: str

    total_jobs: int

    role_categories: int
    locations: int

    fresher_jobs: int
    early_career_jobs: int

    fresher_percentage: float | None

    valid_salary_jobs: int
    salary_coverage_percentage: float | None

    min_salary_samples: int
    meets_minimum_salary_sample: bool

    average_salary_lpa: float | None
    median_salary_lpa: float | None

    remote_jobs: int
    hybrid_jobs: int
    onsite_jobs: int

    jobs_with_recorded_skills: int
    unique_skill_labels: int

    skill_coverage_percentage: float | None

    roles: list[CompanyRoleItem]
    location_items: list[CompanyLocationItem]
    skills: list[CompanySkillItem]