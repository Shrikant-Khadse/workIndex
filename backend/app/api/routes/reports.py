from typing import Annotated

from fastapi import (
    APIRouter,
    Query,
    HTTPException,
    Response
)

from app.schemas.reports import (
    ReportType,
    ReportFilters,
    ReportCatalogResponse
)

from app.repositories.report_repository import (
    get_report_catalog,
    export_report,
    ExportLimitError
)


router = APIRouter(
    prefix="/reports",
    tags=["Reports and Exports"]
)


@router.get(
    "/catalog",
    response_model=ReportCatalogResponse
)
def report_catalog():

    return get_report_catalog()


@router.get(
    "/export/{report_type}"
)
def download_report(
    report_type: ReportType,

    filters: Annotated[
        ReportFilters,
        Query()
    ]
):

    try:

        csv_bytes, row_count = export_report(
            report_type,

            filters
        )

    except ExportLimitError as error:

        raise HTTPException(

            status_code=413,

            detail=str(error)

        ) from error

    filename = (
        f"fresherhire_{report_type}.csv"
    )

    return Response(

        content=csv_bytes,

        media_type="text/csv",

        headers={

            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),

            "X-Export-Rows": str(row_count),

            "Cache-Control": "no-store"
        }
    )