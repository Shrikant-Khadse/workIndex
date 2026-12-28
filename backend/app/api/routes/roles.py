"""
WorkIndex
Role Intelligence REST API
"""

from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.filters import JobFilters

from app.schemas.role_intelligence import (
    RoleOverviewResponse,
    RoleSkill,
    RoleSkillFilters
)

from app.repositories.role_repository import (
    get_role_overview,
    get_role_top_skills
)


router = APIRouter(

    prefix="/roles",

    tags=["Role Intelligence"]

)


@router.get(

    "/overview",

    response_model=RoleOverviewResponse

)

def role_overview(

    filters: Annotated[JobFilters, Query()]

):

    try:

        return get_role_overview(
            filters
        )

    except SQLAlchemyError:

        raise HTTPException(

            status_code=503,

            detail="Role analytics are unavailable."

        )


@router.get(

    "/top-skills",

    response_model=list[RoleSkill]

)

def role_top_skills(

    filters: Annotated[RoleSkillFilters, Query()]

):

    try:

        return get_role_top_skills(
            filters
        )

    except SQLAlchemyError:

        raise HTTPException(

            status_code=503,

            detail="Role skill analytics are unavailable."

        )