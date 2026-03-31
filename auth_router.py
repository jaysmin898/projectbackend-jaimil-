from fastapi import APIRouter
from schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from controllers import auth_controller

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=201,
    summary="Register a new user / trainer / admin",
)
async def register(payload: RegisterRequest):
    """
    Creates a new account and returns a JWT token immediately.

    - **role**: `user` | `trainer` | `admin`
    - Trainers are created with `status = pending` until approved by admin.
    """
    return await auth_controller.register_user(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT token",
)
async def login(payload: LoginRequest):
    """
    Authenticates credentials and returns a Bearer token.

    - **role** must match the account's registered role.
    """
    return await auth_controller.login_user(payload)
