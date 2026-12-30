"""Platform administrator security evidence API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_platform_admin
from app.db.session import get_db_session
from app.models.platform_security_evidence import PlatformSecurityEvidence
from app.models.platform_security_incident import PlatformSecurityIncident
from app.models.user import User
from app.schemas.platform_security_evidence import (
    PlatformSecurityEvidenceCreate,
    PlatformSecurityEvidenceResponse,
)

router = APIRouter(prefix="/platform/security-incidents", tags=["platform-security"])


def serialize_evidence(item: PlatformSecurityEvidence) -> PlatformSecurityEvidenceResponse:
    return PlatformSecurityEvidenceResponse(
        id=str(item.id), incident_id=str(item.incident_id),
        evidence_type=item.evidence_type, description=item.description,
        source_reference=item.source_reference, sha256_digest=item.sha256_digest,
        created_at=item.created_at,
    )


@router.get("/{incident_id}/evidence", response_model=list[PlatformSecurityEvidenceResponse])
async def list_incident_evidence(
    incident_id: str,
    _admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> list[PlatformSecurityEvidenceResponse]:
    try:
        parsed_id = UUID(incident_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Incident not found") from exc
    incident = await session.get(PlatformSecurityIncident, parsed_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    items = (await session.scalars(
        select(PlatformSecurityEvidence)
        .where(PlatformSecurityEvidence.incident_id == parsed_id)
        .order_by(PlatformSecurityEvidence.created_at.asc())
    )).all()
    return [serialize_evidence(item) for item in items]


@router.post("/{incident_id}/evidence", response_model=PlatformSecurityEvidenceResponse, status_code=201)
async def add_incident_evidence(
    incident_id: str,
    payload: PlatformSecurityEvidenceCreate,
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db_session),
) -> PlatformSecurityEvidenceResponse:
    try:
        parsed_id = UUID(incident_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Incident not found") from exc
    incident = await session.get(PlatformSecurityIncident, parsed_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    item = PlatformSecurityEvidence(
        incident_id=parsed_id, evidence_type=payload.evidence_type,
        description=payload.description, source_reference=payload.source_reference,
        sha256_digest=payload.sha256_digest.lower() if payload.sha256_digest else None,
        recorded_by_user_id=admin.id,
    )
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return serialize_evidence(item)
