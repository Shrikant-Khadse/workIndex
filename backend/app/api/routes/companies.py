from typing import Annotated

from fastapi import (
    APIRouter,
    Query,
    HTTPException
)

from app.schemas.company_intelligence import (
    CompanyFilters,
    CompanyOverviewResponse,
    CompanyProfileFilters,
    CompanyProfileResponse
)

from app.repositories.company_repository import (
    get_company_overview,
    get_company_profile
)


router = APIRouter(
    prefix="/companies",
    tags=["Company Intelligence"]
)


@router.get(
    "/overview",
    response_model=CompanyOverviewResponse
)
def company_overview(
    filters: Annotated[
        CompanyFilters,
        Query()
    ]
):

    return get_company_overview(filters)


@router.get(
    "/profile",
    response_model=CompanyProfileResponse
)
def company_profile(
    filters: Annotated[
        CompanyProfileFilters,
        Query()
    ]
):

    profile = get_company_profile(filters)

    if profile is None:

        raise HTTPException(
            status_code=404,
            detail="Company not found"
        )

    return profile