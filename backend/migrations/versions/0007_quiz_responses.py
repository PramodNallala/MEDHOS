"""Persist learner responses separately from private answer keys."""
from alembic import op
from app.db.base import Base
from app.models import skillmatrix  # noqa: F401
revision = "0007_quiz_responses"
down_revision = "0006_achievements_notifications"
branch_labels = None
depends_on = None
def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), tables=[Base.metadata.tables["quiz_responses"]])
def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), tables=[Base.metadata.tables["quiz_responses"]])
