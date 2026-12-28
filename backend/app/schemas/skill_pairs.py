"""
WorkIndex
Advanced Skill Combination Schemas
"""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class SkillPairFilters(JobFilters):

    top_n: int = Field(default=25, ge=1, le=100)

    sort_by: Literal[
        "demand",
        "lift",
        "salary"
    ] = "demand"

    min_association_jobs: int = Field(default=30, ge=1)

    min_salary_samples: int = Field(default=30, ge=1)


class SkillPair(BaseModel):

    skill_one_id: int
    skill_two_id: int

    skill_one: str
    skill_two: str

    pair_jobs: int
    support_percentage: float

    eligible_pair_jobs: int

    association_support_percentage: float | None

    confidence_one_to_two: float | None
    confidence_two_to_one: float | None

    lift: float | None

    salary_sample_size: int
    salary_coverage_percentage: float

    average_salary_lpa: float | None
    minimum_salary_lpa: float | None
    maximum_salary_lpa: float | None


class SkillPairResponse(BaseModel):

    total_jobs: int

    jobs_with_recorded_skills: int

    source: Literal["summary", "dynamic"]

    sort_by: str

    items: list[SkillPair]


class RolePairFilters(JobFilters):

    top_n: int = Field(default=10, ge=1, le=25)


class RolePair(BaseModel):

    role_id: int

    role_name: str

    pair_rank: int

    skill_one_id: int
    skill_two_id: int

    skill_one: str
    skill_two: str

    pair_jobs: int

    support_percentage: float


class RolePairResponse(BaseModel):

    total_jobs: int

    total_roles: int

    source: Literal["summary", "dynamic"]

    items: list[RolePair]