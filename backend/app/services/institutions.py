"""Institution registration, review and public discovery services."""
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.institution import Institution
from app.models.membership import InstitutionMembership
from app.models.user import User
from app.services.audit import record_audit_event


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


async def review_institution(
    session: AsyncSession,
    *,
    institution_id: UUID,
    reviewer: User,
    decision: str,
    reason: str,
) -> tuple[Institution, InstitutionMembership]:
    """Approve or reject a pending institution and its initial owner atomically."""
    if decision not in {"approve", "reject"}:
        raise ValueError("Decision must be approve or reject")

    institution = await session.scalar(
        select(Institution)
        .where(Institution.id == institution_id)
        .with_for_update()
    )
    if institution is None:
        raise LookupError("Institution not found")
    if institution.status != "pending_review":
        raise ValueError("Only institutions pending review can be reviewed")

    membership = await session.scalar(
        select(InstitutionMembership)
        .where(
            InstitutionMembership.institution_id == institution_id,
            InstitutionMembership.role == "institution_admin",
            InstitutionMembership.status == "pending",
        )
        .with_for_update()
    )
    if membership is None:
        raise ValueError("Pending institution administrator membership was not found")

    approved = decision == "approve"
    institution.status = "active" if approved else "rejected"
    membership.status = "active" if approved else "rejected"
    await record_audit_event(
        session,
        institution_id=institution.id,
        actor_user_id=reviewer.id,
        action=f"institution.{decision}",
        resource_type="institution",
        resource_id=str(institution.id),
        metadata={"reason": reason, "previous_status": "pending_review"},
    )
    await session.commit()
    await session.refresh(institution)
    await session.refresh(membership)
    return institution, membership


async def list_pending_institutions(
    session: AsyncSession, *, limit: int = 50, offset: int = 0
) -> list[Institution]:
    """Return only pending-review institutions for the platform review queue."""
    statement = (
        select(Institution)
        .where(Institution.status == "pending_review")
        .order_by(Institution.created_at.asc(), Institution.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list((await session.scalars(statement)).all())


async def discover_active_institutions(
    session: AsyncSession, *, search: str | None, limit: int, offset: int
) -> list[Institution]:
    statement = select(Institution).where(Institution.status == "active")
    if search:
        statement = statement.where(Institution.name.ilike(f"%{search.strip()}%"))
    statement = statement.order_by(Institution.name.asc()).limit(limit).offset(offset)
    return list((await session.scalars(statement)).all())
