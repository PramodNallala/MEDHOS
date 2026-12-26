"""Achievement tiers, certificates and notification delivery records."""

from alembic import op

from app.db.base import Base
from app.models import achievements_notifications  # noqa: F401 - register tables

revision = "0006_achievements_notifications"
down_revision = "0005_skillmatrix"
branch_labels = None
depends_on = None

TABLES = (
    "achievement_definitions",
    "achievement_awards",
    "notification_contacts",
    "notification_preferences",
    "notification_events",
    "notification_deliveries",
)


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in TABLES])


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in reversed(TABLES)])
