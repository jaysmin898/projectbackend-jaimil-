from fastapi import HTTPException, status
from bson import ObjectId

from config.database import get_database
from schemas.auth import RegisterRequest, LoginRequest
from utils.security import hash_password, verify_password, create_access_token
from utils.helpers import doc_to_dict, utc_now_str, today_date_str


async def register_user(payload: RegisterRequest) -> dict:
    db = get_database()

    # Check duplicate email
    existing = await db["users"].find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    doc = {
        "name": payload.name,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": payload.role,
        "age": payload.age,
        "height": payload.height,
        "weight": payload.weight,
        "gender": payload.gender,
        "goal": payload.goal,
        "status": "active" if payload.role != "trainer" else "pending",
        "joined": today_date_str(),
        "created_at": utc_now_str(),
        # fitness defaults
        "calories_goal": 2400,
        "calories_consumed": 0,
        "overall_progress": 0,
        "macros": {"protein": 0, "carbs": 0, "fats": 0},
        "trainer_id": None,
        "assigned_workout": None,
        "assigned_diet": None,
        "progress_data": [],
        # trainer-specific
        "certification": None,
        "experience": None,
        "specialization": None,
        "client_count": 0,
    }

    result = await db["users"].insert_one(doc)
    doc["_id"] = result.inserted_id
    user = doc_to_dict(doc)

    token = create_access_token({"sub": user["id"], "role": user["role"]})
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user)}


async def login_user(payload: LoginRequest) -> dict:
    db = get_database()

    user_doc = await db["users"].find_one({"email": payload.email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user_doc.get("role") != payload.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is not registered as '{payload.role}'",
        )

    if user_doc.get("status") == "inactive":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact admin.",
        )

    user = doc_to_dict(user_doc)
    token = create_access_token({"sub": user["id"], "role": user["role"]})
    return {"access_token": token, "token_type": "bearer", "user": _safe_user(user)}


def _safe_user(user: dict) -> dict:
    """Strip sensitive fields before returning to client."""
    return {k: v for k, v in user.items() if k not in ("password_hash",)}
