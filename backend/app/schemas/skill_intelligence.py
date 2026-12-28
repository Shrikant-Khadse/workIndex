"""
WorkIndex
Skill Intelligence Schemas
"""

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class SkillFilters(JobFilters):

    top_n: int = Field(
        default=25,
        ge=1,
        le=100
    )


class SkillDemand(BaseModel):

    skill_id: int

    skill_name: str

    skill_rank: int

    jobs_requiring_skill: int

    demand_percentage: float

    fresher_jobs: int

    fresher_percentage: float

    valid_salary_jobs: int

    salary_coverage_percentage: float

    average_salary_lpa: float | None


class SkillOverviewResponse(BaseModel):

    total_jobs: int

    jobs_with_skills: int

    unique_skills: int

    skill_relationships: int

    skill_coverage_percentage: float | None

    average_skills_per_job: float | None

    skills: list[SkillDemand]