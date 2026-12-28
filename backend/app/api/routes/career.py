from fastapi import APIRouter, HTTPException

from app.schemas.career_intelligence import (
    CareerMatchRequest,
    CareerMatchResponse,
    SkillGapRequest,
    SkillGapResponse
)

from app.repositories.career_repository import (
    get_career_matches,
    get_skill_gap_analysis,
    UnknownSkillsError
)


router = APIRouter(
    prefix="/career",
    tags=["Career Intelligence"]
)


@router.post(
    "/match",
    response_model=CareerMatchResponse
)
def career_match(
    request: CareerMatchRequest
):

    try:

        return get_career_matches(request)

    except UnknownSkillsError as error:

        raise HTTPException(
            status_code=422,

            detail={
                "message": "Unknown skill IDs",
                "skill_ids": error.skill_ids
            }

        ) from error


@router.post(
    "/skill-gap",
    response_model=SkillGapResponse
)
def skill_gap(
    request: SkillGapRequest
):

    try:

        return get_skill_gap_analysis(request)

    except UnknownSkillsError as error:

        raise HTTPException(
            status_code=422,

            detail={
                "message": "Unknown skill IDs",
                "skill_ids": error.skill_ids
            }

        ) from error