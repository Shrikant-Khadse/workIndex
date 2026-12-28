from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.business_insights import (
    InsightFilters,
    BusinessInsightsResponse
)

from app.repositories.insight_repository import (
    get_business_insights
)


router = APIRouter(
    prefix="/insights",
    tags=["Business Insights"]
)


@router.get(
    "",
    response_model=BusinessInsightsResponse
)
def business_insights(
    filters: Annotated[
        InsightFilters,
        Query()
    ]
):

    return get_business_insights(filters)