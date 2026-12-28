from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


ReportType = Literal[
    "jobs",
    "roles",
    "skills",
    "locations",
    "companies",
    "salary",
    "insights"
]


class ReportFilters(JobFilters):

    min_salary_samples: int = Field(
        default=10,
        ge=1,
        le=10000
    )


class ReportCatalogItem(BaseModel):

    report_type: ReportType

    title: str

    description: str

    file_format: str = "CSV"


class ReportCatalogResponse(BaseModel):

    total_reports: int

    reports: list[ReportCatalogItem]