from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class LocationFilters(JobFilters):

    sort_by: Literal[
        "demand",
        "fresher_jobs",
        "fresher_percentage",
        "remote_jobs",
        "salary_coverage"
    ] = "demand"

    min_jobs: int = Field(
        default=1,
        ge=1,
        le=1000000
    )


class LocationItem(BaseModel):

    location_id: int | None
    city_name: str

    is_remote_label: bool

    location_rank: int

    total_jobs: int

    company_labels: int
    role_categories: int

    fresher_jobs: int
    early_career_jobs: int
    unknown_experience_jobs: int

    valid_salary_jobs: int

    remote_jobs: int
    hybrid_jobs: int
    onsite_jobs: int

    market_share_percentage: float | None

    fresher_percentage: float | None
    fresher_market_share_percentage: float | None

    early_career_percentage: float | None

    salary_coverage_percentage: float | None


class LocationOverviewResponse(BaseModel):

    total_jobs: int
    total_location_labels: int
    total_groups: int
    qualifying_groups: int

    total_fresher_jobs: int
    total_remote_jobs: int

    remote_location_label_jobs: int

    sort_by: str
    min_jobs: int

    locations: list[LocationItem]
class LocationBreakdownFilters(JobFilters):

    top_n: int = Field(
        default=10,
        ge=1,
        le=25
    )

    min_jobs: int = Field(
        default=1,
        ge=1,
        le=1000000
    )


class LocationRoleItem(BaseModel):

    location_id: int | None
    city_name: str

    role_id: int
    role_name: str

    role_rank: int

    location_total_jobs: int
    role_jobs: int
    fresher_jobs: int

    role_share_percentage: float


class LocationSkillItem(BaseModel):

    location_id: int | None
    city_name: str

    skill_id: int
    skill_name: str

    skill_rank: int

    location_total_jobs: int
    jobs_requiring_skill: int
    fresher_jobs: int

    demand_percentage: float


class LocationBreakdownResponse(BaseModel):

    total_jobs: int
    total_groups: int

    qualifying_groups: int
    qualifying_jobs: int

    top_n: int
    min_jobs: int

    role_items: list[LocationRoleItem]
    skill_items: list[LocationSkillItem]