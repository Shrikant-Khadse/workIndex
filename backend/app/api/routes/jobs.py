from typing import Annotated

from fastapi import (
    APIRouter,
    Query,
    Path,
    HTTPException
)

from app.schemas.job_explorer import (
    JobExplorerFilters,
    JobExplorerResponse,
    JobDetailResponse
)

from app.repositories.job_repository import (
    get_jobs,
    get_job_detail
)


router = APIRouter(
    prefix="/jobs",
    tags=["Job Explorer"]
)


@router.get(
    "",
    response_model=JobExplorerResponse
)
def jobs(
    filters: Annotated[
        JobExplorerFilters,
        Query()
    ]
):

    return get_jobs(filters)


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse
)
def job_detail(
    job_id: Annotated[int, Path(gt=0)]
):

    job = get_job_detail(job_id)

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Job posting not found"
        )

    return job