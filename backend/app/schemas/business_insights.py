from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.filters import JobFilters


class InsightFilters(JobFilters):

    min_salary_samples: int = Field(
        default=10,
        ge=1,
        le=10000
    )


class BusinessInsightItem(BaseModel):

    insight_id: str

    category: str

    title: str
    description: str

    metric_value: float

    metric_unit: Literal[
        "count",
        "percentage",
        "lpa"
    ]

    numerator: int | None = None
    denominator: int | None = None

    sample_size: int | None = None

    entity_label: str | None = None

    target_page: str

    filter_key: str | None = None

    filter_value: int | str | None = None


class BusinessInsightsResponse(BaseModel):

    total_jobs: int

    fresher_jobs: int
    early_career_jobs: int

    valid_salary_jobs: int

    snapshot_start: date | None
    snapshot_end: date | None

    min_salary_samples: int

    total_insights: int

    insights: list[BusinessInsightItem]