"""
WorkIndex
Role Intelligence Schemas
"""

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class RoleSummary(BaseModel):

    role_id: int

    role_name: str

    total_jobs: int

    company_labels: int

    locations: int

    fresher_jobs: int

    early_career_jobs: int

    unknown_experience_jobs: int

    valid_salary_jobs: int

    average_salary_lpa: float | None

    median_salary_lpa: float | None

    remote_jobs: int

    hybrid_jobs: int

    onsite_jobs: int

    market_share_percentage: float

    fresher_percentage: float

    early_career_percentage: float

    salary_coverage_percentage: float

    demand_rank: int


class RoleOverviewResponse(BaseModel):

    total_jobs: int

    total_roles: int

    roles: list[RoleSummary]


class RoleSkillFilters(JobFilters):

    top_n: int = Field(
        default=10,
        ge=1,
        le=25
    )


class RoleSkill(BaseModel):

    role_id: int

    role_name: str

    skill_id: int

    skill_name: str

    skill_rank: int

    jobs_requiring_skill: int

    demand_percentage: float