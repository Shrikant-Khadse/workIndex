from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.location_intelligence import (
    LocationFilters,
    LocationOverviewResponse,
    LocationBreakdownFilters,
    LocationBreakdownResponse
)

from app.repositories.location_repository import (
    get_location_overview,
    get_location_breakdown
)


router = APIRouter(
    prefix="/locations",
    tags=["Location Intelligence"]
)


@router.get(
    "/overview",
    response_model=LocationOverviewResponse
)
def location_overview(
    filters: Annotated[
        LocationFilters,
        Query()
    ]
):

    return get_location_overview(filters)


@router.get(
    "/breakdown",
    response_model=LocationBreakdownResponse
)
def location_breakdown(
    filters: Annotated[
        LocationBreakdownFilters,
        Query()
    ]
):

    return get_location_breakdown(filters)