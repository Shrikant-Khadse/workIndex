"""
WorkIndex
Filter Options REST API
"""

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.filter_options import (
    FilterOptions,
    SearchOptions
)

from app.repositories.filter_options_repository import (
    get_filter_options,
    search_options
)


router = APIRouter(

    prefix="/filters",

    tags=["Filters"]

)


@router.get(
    "/options",
    response_model=FilterOptions
)
def filter_options():

    try:

        return get_filter_options()

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Filter options are unavailable."
        )


@router.get(
    "/companies",
    response_model=SearchOptions
)
def company_options(

    search: str = Query(
        default="",
        max_length=100
    ),

    limit: int = Query(
        default=20,
        ge=1,
        le=50
    ),

    offset: int = Query(
        default=0,
        ge=0
    )

):

    try:

        return search_options(
            "companies",
            search,
            limit,
            offset
        )

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Company options are unavailable."
        )


@router.get(
    "/skills",
    response_model=SearchOptions
)
def skill_options(

    search: str = Query(
        default="",
        max_length=100
    ),

    limit: int = Query(
        default=20,
        ge=1,
        le=50
    ),

    offset: int = Query(
        default=0,
        ge=0
    )

):

    try:

        return search_options(
            "skills",
            search,
            limit,
            offset
        )

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Skill options are unavailable."
        )