"""
WorkIndex
Filter Options Response Schemas
"""

from datetime import date

from pydantic import BaseModel, Field


class IdOption(BaseModel):

    value: int = Field(gt=0)

    label: str

    job_count: int = Field(ge=0)


class TextOption(BaseModel):

    value: str

    label: str

    job_count: int = Field(ge=0)


class SalaryBounds(BaseModel):

    minimum_lpa: float | None

    maximum_lpa: float | None

    valid_salary_jobs: int = Field(ge=0)


class FilterOptions(BaseModel):

    roles: list[IdOption]

    locations: list[IdOption]

    work_modes: list[TextOption]

    career_stages: list[TextOption]

    salary: SalaryBounds

    snapshot_start: date | None

    snapshot_end: date | None


class SearchOptions(BaseModel):

    items: list[IdOption]

    limit: int

    offset: int

    has_more: bool