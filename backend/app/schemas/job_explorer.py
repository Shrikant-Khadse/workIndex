from datetime import date

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class JobExplorerFilters(JobFilters):

    search: str | None = Field(
        default=None,
        max_length=150
    )

    valid_salary_only: bool = False

    sort_by: Literal[
        "job_id",
        "title",
        "salary_high",
        "salary_low",
        "experience_low"
    ] = "job_id"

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


class JobSkillItem(BaseModel):

    skill_id: int
    skill_name: str


class JobListItem(BaseModel):

    job_id: int
    job_title: str

    company_id: int
    company_name: str

    role_id: int
    role_name: str

    location_id: int | None
    city_name: str

    work_mode: str | None

    experience_known: bool

    experience_min_yrs: float | None
    experience_max_yrs: float | None

    is_fresher_friendly: bool | None
    is_early_career: bool | None

    salary_valid: bool

    salary_status: str | None

    salary_min_lpa: float | None
    salary_max_lpa: float | None
    salary_midpoint_lpa: float | None

    scraped_at: date | None

    recorded_skill_count: int

    skills: list[JobSkillItem]


class JobExplorerResponse(BaseModel):

    total_jobs: int

    fresher_jobs: int
    valid_salary_jobs: int

    search: str | None
    sort_by: str

    valid_salary_only: bool

    page: int
    page_size: int
    total_pages: int
    has_more: bool

    jobs: list[JobListItem]


class JobDetailResponse(JobListItem):

    job_description: str | None

    job_url: str | None

    experience_raw: str | None

    salary_raw: str | None

    posted_date_raw: str | None

    data_source: str | None