from fastapi import APIRouter, Depends, HTTPException
from schemas.user import UserUpdateRequest, AdminUserEditRequest
from schemas.common import MessageResponse
from controllers import user_controller
from middleware.auth import get_current_user, require_role

router = APIRouter(prefix="/users", tags=["Users"])

# ── Admin-only: list ALL users ────────────────────────────────────
@router.get(
    "",
    summary="[Admin] Get all platform users",
    dependencies=[Depends(require_role("admin"))],
)
async def list_all_users():
    return await user_controller.get_all_users()


# ── Trainer: list only role=user ──────────────────────────────────
@router.get(
    "/clients",
    summary="[Trainer] Get all regular users (potential clients)",
    dependencies=[Depends(require_role("trainer", "admin"))],
)
async def list_users_only():
    return await user_controller.get_users_only()


# ── Trainer: get MY assigned clients ─────────────────────────────
@router.get(
    "/my-clients",
    summary="[Trainer] Get clients assigned to the current trainer",
)
async def my_clients(current_user: dict = Depends(require_role("trainer"))):
    return await user_controller.get_clients_for_trainer(current_user["id"])


# ── GET single user by id ─────────────────────────────────────────
@router.get(
    "/{user_id}",
    summary="Get user by ID",
)
async def get_user(
    user_id: str,
    current_user: dict = Depends(get_current_user),
):
    # Fetch the target user first
    user = await user_controller.get_user_by_id(user_id)
    
    # 1. Regular users can ONLY access their own profile
    if current_user["role"] == "user" and current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # 2. Trainers can ONLY access their assigned clients or themselves
    if current_user["role"] == "trainer":
        if user.get("trainer_id") != current_user["id"] and current_user["id"] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
            
    # Admins have full access to everything else
    return user


# ── PUT update own profile ────────────────────────────────────────
@router.put(
    "/{user_id}",
    summary="Update user profile (own profile or admin)",
)
async def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    # Standard users and trainers can only update THEIR OWN profile
    if current_user["role"] in ["user", "trainer"] and current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return await user_controller.update_user_profile(user_id, payload)


# ── PUT admin edit ────────────────────────────────────────────────
@router.put(
    "/{user_id}/admin-edit",
    summary="[Admin] Edit any user's role / status / trainer",
    dependencies=[Depends(require_role("admin"))],
)
async def admin_edit_user(user_id: str, payload: AdminUserEditRequest):
    return await user_controller.admin_update_user(user_id, payload)


# ── PUT toggle status ─────────────────────────────────────────────
@router.put(
    "/{user_id}/toggle-status",
    summary="[Admin] Toggle user active / inactive",
    dependencies=[Depends(require_role("admin"))],
)
async def toggle_status(user_id: str):
    return await user_controller.toggle_user_status(user_id)


# ── DELETE user ───────────────────────────────────────────────────
@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="[Admin] Delete a user",
    dependencies=[Depends(require_role("admin"))],
)
async def remove_user(user_id: str):
    return await user_controller.delete_user(user_id)


# ── POST assign workout to client ─────────────────────────────────
@router.post(
    "/{client_id}/assign-workout",
    summary="[Trainer] Assign a workout plan to a client",
    dependencies=[Depends(require_role("trainer", "admin"))],
)
async def assign_workout(client_id: str, plan: dict):
    return await user_controller.assign_workout_to_client(client_id, plan)


# ── POST assign diet to client ────────────────────────────────────
@router.post(
    "/{client_id}/assign-diet",
    summary="[Trainer] Assign a diet plan to a client",
    dependencies=[Depends(require_role("trainer", "admin"))],
)
async def assign_diet(client_id: str, plan: dict):
    return await user_controller.assign_diet_to_client(client_id, plan)
