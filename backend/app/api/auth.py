"""Public registration/login and authenticated identity endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    ACCESS_TOKEN_MINUTES, create_access_token, hash_password, verify_password,
)
from app.db.session import get_db_session
from app.models.user import User
from app.models.platform_security_event import PlatformSecurityEvent
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.schemas.institution_access import MyInstitutionAccessResponse
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])


def _token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user_id=user.id),
        expires_in=ACCESS_TOKEN_MINUTES * 60,
        user=UserPublic(
            id=str(user.id), email=user.email, full_name=user.full_name, status=user.status
        ),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    email = str(payload.email).strip().lower()
    existing = await session.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        email=email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        status="active",
    )
    session.add(user)
    try:
        await session.commit()
        await session.refresh(user)
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    email = str(payload.email).strip().lower()
    user = await session.scalar(select(User).where(User.email == email))
    if user is None or user.status != "active" or not verify_password(
        payload.password, user.password_hash
    ):
        session.add(PlatformSecurityEvent(
            actor_user_id=user.id if user is not None else None,
            event_type="login",
            outcome="failure",
        ))
        await session.commit()
        raise HTTPException(
            status_code=401, detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    session.add(PlatformSecurityEvent(
        actor_user_id=user.id,
        event_type="login",
        outcome="success",
    ))
    await session.commit()
    return _token_response(user)


@router.get("/me", response_model=UserPublic)
async def read_current_user(
    user: User = Depends(get_current_user),
) -> UserPublic:
    return UserPublic(
        id=str(user.id), email=user.email, full_name=user.full_name, status=user.status
    )



@router.get("/me/access", response_model=MyInstitutionAccessResponse)
async def read_my_institution_access(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> MyInstitutionAccessResponse:
    """Return active institution roles for the authenticated global identity."""
    from app.models.institution import Institution
    from app.models.membership import InstitutionMembership

    rows = (await session.execute(
        select(InstitutionMembership, Institution)
        .join(Institution, Institution.id == InstitutionMembership.institution_id)
        .where(
            InstitutionMembership.user_id == user.id,
            InstitutionMembership.status == "active",
            Institution.status == "active",
        )
        .order_by(Institution.name.asc(), InstitutionMembership.role.asc())
    )).all()
    return MyInstitutionAccessResponse(items=[
            {
                "institution_id": membership.institution_id,
                "institution_name": institution.name,
                "institution_slug": institution.slug,
                "role": membership.role.strip().lower(),
            }
            for membership, institution in rows
        ])
