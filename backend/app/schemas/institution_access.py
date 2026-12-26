"""Institution role access response contracts."""
from uuid import UUID

from pydantic import BaseModel


class InstitutionAccessItem(BaseModel):
    institution_id: UUID
    institution_name: str
    institution_slug: str
    role: str


class MyInstitutionAccessResponse(BaseModel):
    items: list[InstitutionAccessItem]
