"""
WorkIndex
Skill Intelligence REST API
"""

from typing import Annotated
from app.schemas.skill_pairs import (
    RolePairFilters,
    RolePairResponse
)

from app.repositories.skill_pair_repository import (
    get_role_skill_pairs
)

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from app.schemas.skill_pairs import (
    SkillPairFilters,
    SkillPairResponse
)

from app.repositories.skill_pair_repository import (
    get_skill_pairs
)
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.skill_intelligence import (
    SkillFilters,
    SkillOverviewResponse
)

from app.repositories.skill_repository import (
    get_skill_overview
)


router = APIRouter(

    prefix="/skills",

    tags=["Skill Intelligence"]

)


@router.get(

    "/overview",

    response_model=SkillOverviewResponse,

    summary="Get filtered skill demand analytics"

)

def skill_overview(

    filters: Annotated[SkillFilters, Query()]

):

    try:

        return get_skill_overview(
            filters
        )

    except SQLAlchemyError:

        raise HTTPException(

            status_code=503,

            detail="Skill analytics are unavailable."

        )
@router.get(
    "/pairs",
    response_model=SkillPairResponse,
    summary="Get advanced skill combination analytics"
)
def skill_pairs(
    filters: Annotated[SkillPairFilters, Query()]
):

    try:

        return get_skill_pairs(filters)

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Skill combination analytics are unavailable."
        )
@router.get(

    "/role-pairs",

    response_model=RolePairResponse,

    summary="Get role-wise skill combinations"

)

def role_skill_pairs(

    filters: Annotated[RolePairFilters, Query()]

):

    try:

        return get_role_skill_pairs(filters)

    except SQLAlchemyError:

        raise HTTPException(

            status_code=503,

            detail="Role skill combinations are unavailable."

        )