"""Institution registration and public discovery services."""
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.user import User


async def register_institution(
    session: AsyncSession,
    *,
    owner: User,
    name: str,
    slug: str,
    city: str | None = None,
    state: str | None = None,
    country: str | None = None,
    website: str | None = None,
    contact_email: str | None = None,
) -> tuple[Institution, InstitutionMembership]:
    """Create a pending institution and a pending owner membership.

    A registration never self-approves an institution or grants active tenant access.
    """
    existing = await session.scalar(
        select(Institution.id).where(func.lower(Institution.slug) == slug.lower())
    )
    if existing is not None:
        raise ValueError("This institution URL is already registered")

    institution = Institution(
        name=name, slug=slug, status="pending_review", city=city, state=state,
        country=country, website=website, contact_email=contact_email, branding={},
    )
    session.add(institution)
    await session.flush()
    membership = InstitutionMembership(
        institution_id=institution.id, user_id=owner.id,
        role="institution_admin", status="pending",
    )
    session.add(membership)
    await session.commit()
    await session.refresh(institution)
    await session.refresh(membership)
    return institution, membership


async def discover_active_institutions(
    session: AsyncSession, *, search: str | None, limit: int, offset: int
) -> list[Institution]:
    statement = select(Institution).where(Institution.status == "active")
    if search:
        statement = statement.where(Institution.name.ilike(f"%{search.strip()}%"))
    statement = statement.order_by(Institution.name.asc()).limit(limit).offset(offset)
    return list((await session.scalars(statement)).all())
