from fastapi import APIRouter, Depends
from controllers import analytics_controller
from middleware.auth import require_role

router = APIRouter(prefix="/analytics", tags=["Analytics"])

_admin_only = Depends(require_role("admin"))


@router.get(
    "/summary",
    summary="[Admin] System-level KPI summary",
    dependencies=[_admin_only],
)
async def summary():
    """Returns total users, trainers, active users, server status."""
    return await analytics_controller.get_system_summary()


@router.get(
    "/user-growth",
    summary="[Admin] Monthly user signup counts (last 6 months)",
    dependencies=[_admin_only],
)
async def user_growth():
    return await analytics_controller.get_user_growth_data()


@router.get(
    "/active-users",
    summary="[Admin] Daily active users (last 7 days)",
    dependencies=[_admin_only],
)
async def active_users():
    return await analytics_controller.get_active_users_data()


@router.get(
    "/workout-logs",
    summary="[Admin] Daily workout log counts (last 7 days)",
    dependencies=[_admin_only],
)
async def workout_logs():
    return await analytics_controller.get_workout_logs_data()
