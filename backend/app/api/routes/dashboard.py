"""
WorkIndex
Dynamic Dashboard REST API
"""

import logging

from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.dashboard import DashboardOverview
from app.schemas.filters import JobFilters

from app.services.dashboard_service import (
    get_dashboard_overview
)


logger = logging.getLogger(__name__)


router = APIRouter(

    prefix="/dashboard",

    tags=["Dashboard"]

)


@router.get(

    "/overview",

    response_model=DashboardOverview,

    summary="Get filtered job market KPIs"

)

def dashboard_overview(

    filters: Annotated[JobFilters, Query()]

):

    try:

        return get_dashboard_overview(
            filters
        )

    except SQLAlchemyError as error:

        logger.warning(
            "Dashboard database error: %s",
            type(error).__name__
        )

        raise HTTPException(

            status_code=503,

            detail="Dashboard database is unavailable."

        )