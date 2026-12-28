from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.filters import JobFilters

from app.schemas.salary_intelligence import (
    SalaryOverviewResponse,
    SalaryComparisonFilters,
    SalaryComparisonResponse
)

from app.repositories.salary_repository import (
    get_salary_overview,
    get_salary_comparison
)


router = APIRouter(
    prefix="/salary",
    tags=["Salary Intelligence"]
)


@router.get(
    "/overview",
    response_model=SalaryOverviewResponse
)
def salary_overview(
    filters: Annotated[JobFilters, Query()]
):
    return get_salary_overview(filters)


@router.get(
    "/comparison",
    response_model=SalaryComparisonResponse
)
def salary_comparison(
    filters: Annotated[
        SalaryComparisonFilters,
        Query()
    ]
):
    return get_salary_comparison(filters)