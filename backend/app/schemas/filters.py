"""
WorkIndex
Global Job Market Filter Schemas
"""

from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    model_validator
)


class JobFilters(BaseModel):

    role_id: int | None = Field(
        default=None,
        gt=0
    )

    location_id: int | None = Field(
        default=None,
        gt=0
    )

    company_id: int | None = Field(
        default=None,
        gt=0
    )

    skill_id: int | None = Field(
        default=None,
        gt=0
    )

    work_mode: Literal[
        "On-site",
        "Remote",
        "Hybrid"
    ] | None = None

    career_stage: Literal[
        "all",
        "fresher",
        "early_career",
        "experienced",
        "unknown"
    ] = "all"

    min_salary_lpa: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False
    )

    max_salary_lpa: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False
    )

    @model_validator(mode="after")
    def validate_salary_range(self):

        if (
            self.min_salary_lpa is not None

            and self.max_salary_lpa is not None

            and self.min_salary_lpa > self.max_salary_lpa
        ):

            raise ValueError(
                "Minimum salary cannot exceed maximum salary."
            )

        return self