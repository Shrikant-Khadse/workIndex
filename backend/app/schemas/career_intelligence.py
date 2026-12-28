from typing import Annotated

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.filters import JobFilters


PositiveSkillID = Annotated[int, Field(gt=0)]


class CareerMatchRequest(JobFilters):

    selected_skill_ids: list[PositiveSkillID] = Field(
        min_length=1,
        max_length=50
    )

    min_match_percentage: float = Field(
        default=1,
        ge=0,
        le=100,
        allow_inf_nan=False
    )

    top_n: int = Field(
        default=25,
        ge=1,
        le=100
    )

    @field_validator("selected_skill_ids")
    @classmethod
    def remove_duplicate_skills(cls, values):

        return list(dict.fromkeys(values))


class CareerSkillItem(BaseModel):

    skill_id: int
    skill_name: str


class MatchBandItem(BaseModel):

    label: str
    job_count: int


class CareerMatchItem(BaseModel):

    match_rank: int

    job_id: int
    job_title: str

    company_id: int
    company_name: str

    role_id: int
    role_name: str

    location_id: int | None
    city_name: str

    work_mode: str | None

    is_fresher_friendly: bool | None

    salary_midpoint_lpa: float | None

    recorded_skill_count: int
    matched_skill_count: int
    missing_skill_count: int

    match_percentage: float

    matched_skills: list[CareerSkillItem]
    missing_skills: list[CareerSkillItem]


class CareerMatchResponse(BaseModel):

    total_jobs: int

    jobs_with_recorded_skills: int
    jobs_without_recorded_skills: int

    jobs_with_any_match: int
    full_match_jobs: int

    qualifying_jobs: int

    average_match_percentage: float | None

    min_match_percentage: float

    selected_skills: list[CareerSkillItem]

    match_distribution: list[MatchBandItem]

    matches: list[CareerMatchItem]

class SkillGapRequest(CareerMatchRequest):

    min_match_percentage: float = Field(
        default=25,
        ge=1,
        le=100,
        allow_inf_nan=False
    )

    top_n: int = Field(
        default=20,
        ge=1,
        le=100
    )

    min_skill_jobs: int = Field(
        default=1,
        ge=1,
        le=1000000
    )

    sort_by: Literal[
        "demand",
        "match_gain",
        "threshold_gain"
    ] = "demand"


class SkillGapItem(BaseModel):

    priority_rank: int

    skill_id: int
    skill_name: str

    jobs_requiring_skill: int

    demand_percentage: float

    affected_jobs_with_existing_match: int

    newly_reaching_threshold_jobs: int

    newly_full_match_jobs: int

    potential_average_gain_pp: float

    potential_average_match_percentage: float

    potential_qualifying_jobs: int


class SkillGapResponse(BaseModel):

    total_jobs: int

    jobs_with_recorded_skills: int
    jobs_without_recorded_skills: int

    jobs_with_any_match: int

    current_qualifying_jobs: int

    current_average_match_percentage: float | None

    target_match_percentage: float

    qualifying_skill_labels: int

    min_skill_jobs: int
    sort_by: str

    selected_skills: list[CareerSkillItem]

    recommendations: list[SkillGapItem]