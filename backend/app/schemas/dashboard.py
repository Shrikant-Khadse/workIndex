"""
WorkIndex
Dashboard Response Schemas
"""

from pydantic import BaseModel, Field


class DashboardOverview(BaseModel):

    total_jobs: int = Field(ge=0)

    company_labels: int = Field(ge=0)

    role_categories: int = Field(ge=0)

    locations: int = Field(ge=0)

    fresher_jobs: int = Field(ge=0)

    early_career_jobs: int = Field(ge=0)

    unknown_experience_jobs: int = Field(ge=0)

    valid_salary_jobs: int = Field(ge=0)

    average_salary_lpa: float | None

    median_salary_lpa: float | None

    remote_jobs: int = Field(ge=0)

    hybrid_jobs: int = Field(ge=0)

    onsite_jobs: int = Field(ge=0)

    fresher_percentage: float | None

    early_career_percentage: float | None

    valid_salary_percentage: float | None