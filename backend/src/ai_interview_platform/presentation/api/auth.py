from fastapi import APIRouter, Depends, Header, HTTPException, status

from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_interview_platform.domain.enums import UserRole
from ai_interview_platform.infrastructure.database.models import UserModel
from ai_interview_platform.infrastructure.security.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from ai_interview_platform.presentation.dependencies import get_db_session


router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.CANDIDATE


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthUserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: UserRole


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserResponse


@router.post("/register", response_model=AuthTokenResponse)
async def register(
    req: RegisterRequest, session: AsyncSession = Depends(get_db_session)
):
    # Check if user email already exists
    result = await session.execute(
        select(UserModel).where(UserModel.email == req.email.lower().strip())
    )
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email address already exists.",
        )

    user = UserModel(
        name=req.name.strip(),
        email=req.email.lower().strip(),
        hashed_password=hash_password(req.password),
        role=req.role,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
        name=user.name,
    )

    return AuthTokenResponse(
        access_token=token,
        user=AuthUserResponse(
            id=str(user.id),
            name=user.name,
            email=user.email,
            role=user.role,
        ),
    )


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    req: LoginRequest, session: AsyncSession = Depends(get_db_session)
):
    result = await session.execute(
        select(UserModel).where(UserModel.email == req.email.lower().strip())
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
        name=user.name,
    )

    return AuthTokenResponse(
        access_token=token,
        user=AuthUserResponse(
            id=str(user.id),
            name=user.name,
            email=user.email,
            role=user.role,
        ),
    )


@router.get("/me", response_model=AuthUserResponse)
async def get_me(authorization: str | None = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header.",
        )

    token = authorization.split(" ")[1]
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )

    return AuthUserResponse(
        id=payload["sub"],
        name=payload["name"],
        email=payload["email"],
        role=UserRole(payload["role"]),
    )
