from fastapi import HTTPException, status
from bson import ObjectId

from config.database import get_database
from schemas.user import UserUpdateRequest, AdminUserEditRequest
from utils.helpers import doc_to_dict, utc_now_str, validate_object_id




def _safe(user: dict) -> dict:
    return {k: v for k, v in user.items() if k != "password_hash"}


# ── GET all users ─────────────────────────────────────────────────
async def get_all_users() -> list[dict]:
    db = get_database()
    cursor = db["users"].find({"role": {"$in": ["user", "trainer", "admin"]}})
    users = []
    async for doc in cursor:
        users.append(_safe(doc_to_dict(doc)))
    return users


# ── GET only role=user ────────────────────────────────────────────
async def get_users_only() -> list[dict]:
    db = get_database()
    cursor = db["users"].find({"role": "user"})
    users = []
    async for doc in cursor:
        users.append(_safe(doc_to_dict(doc)))
    return users


# ── GET only role=trainer ─────────────────────────────────────────
async def get_trainers_only() -> list[dict]:
    db = get_database()
    cursor = db["users"].find({"role": "trainer"})
    trainers = []
    async for doc in cursor:
        trainers.append(_safe(doc_to_dict(doc)))
    return trainers


# ── GET single user ───────────────────────────────────────────────
async def get_user_by_id(user_id: str) -> dict:
    db = get_database()
    doc = await db["users"].find_one({"_id": validate_object_id(user_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="User not found")
    return _safe(doc_to_dict(doc))


# ── PUT update own profile (user / trainer) ───────────────────────
async def update_user_profile(user_id: str, payload: UserUpdateRequest) -> dict:
    db = get_database()

    update_data = payload.model_dump(exclude_none=True)

    # Flatten macros to nested dict
    if "macros" in update_data and update_data["macros"]:
        update_data["macros"] = update_data["macros"]

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = await db["users"].find_one_and_update(
        {"_id": validate_object_id(user_id)},
        {"$set": {**update_data, "updated_at": utc_now_str()}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return _safe(doc_to_dict(result))


# ── PUT admin edit any user ───────────────────────────────────────
async def admin_update_user(user_id: str, payload: AdminUserEditRequest) -> dict:
    db = get_database()
    update_data = payload.model_dump(exclude_none=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = await db["users"].find_one_and_update(
        {"_id": validate_object_id(user_id)},
        {"$set": {**update_data, "updated_at": utc_now_str()}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return _safe(doc_to_dict(result))


# ── PUT toggle user status (active ↔ inactive) ─────────────────────
async def toggle_user_status(user_id: str) -> dict:
    db = get_database()
    doc = await db["users"].find_one({"_id": validate_object_id(user_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="User not found")

    new_status = "inactive" if doc.get("status") == "active" else "active"
    result = await db["users"].find_one_and_update(
        {"_id": validate_object_id(user_id)},
        {"$set": {"status": new_status, "updated_at": utc_now_str()}},
        return_document=True,
    )
    return _safe(doc_to_dict(result))


# ── DELETE user ───────────────────────────────────────────────────
async def delete_user(user_id: str) -> dict:
    db = get_database()
    result = await db["users"].delete_one({"_id": validate_object_id(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}


# ── GET clients assigned to a trainer ─────────────────────────────
async def get_clients_for_trainer(trainer_id: str) -> list[dict]:
    db = get_database()
    cursor = db["users"].find({"role": "user", "trainer_id": trainer_id})
    clients = []
    async for doc in cursor:
        clients.append(_safe(doc_to_dict(doc)))
    return clients


# ── POST assign workout to client ─────────────────────────────────
async def assign_workout_to_client(client_id: str, plan: dict) -> dict:
    db = get_database()
    result = await db["users"].find_one_and_update(
        {"_id": validate_object_id(client_id)},
        {"$set": {"assigned_workout": plan, "updated_at": utc_now_str()}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Client not found")
    return _safe(doc_to_dict(result))


# ── POST assign diet to client ────────────────────────────────────
async def assign_diet_to_client(client_id: str, plan: dict) -> dict:
    db = get_database()
    result = await db["users"].find_one_and_update(
        {"_id": validate_object_id(client_id)},
        {"$set": {"assigned_diet": plan, "updated_at": utc_now_str()}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Client not found")
    return _safe(doc_to_dict(result))
