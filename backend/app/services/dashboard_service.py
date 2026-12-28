"""
WorkIndex
Dynamic Dashboard Business Logic
"""

from app.schemas.filters import JobFilters

from app.schemas.dashboard import (
    DashboardOverview
)

from app.repositories.dashboard_repository import (
    execute_dashboard_query
)


def get_dashboard_overview(

    filters: JobFilters

) -> DashboardOverview:

    dashboard_data = execute_dashboard_query(
        filters
    )

    return DashboardOverview.model_validate(
        dashboard_data
    )