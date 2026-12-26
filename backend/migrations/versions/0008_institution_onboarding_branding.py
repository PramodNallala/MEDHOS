"""Add institution onboarding metadata and brand configuration."""
from alembic import op
import sqlalchemy as sa

revision = "0008_institution_onboarding"
down_revision = "0007_quiz_responses"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("institutions", sa.Column("city", sa.String(length=120), nullable=True))
    op.add_column("institutions", sa.Column("state", sa.String(length=120), nullable=True))
    op.add_column("institutions", sa.Column("country", sa.String(length=120), nullable=True))
    op.add_column("institutions", sa.Column("website", sa.String(length=300), nullable=True))
    op.add_column("institutions", sa.Column("contact_email", sa.String(length=320), nullable=True))
    op.add_column("institutions", sa.Column("logo_url", sa.String(length=1000), nullable=True))
    op.add_column("institutions", sa.Column(
        "branding", sa.JSON(), nullable=False, server_default=sa.text("'{}'"),
    ))


def downgrade() -> None:
    op.drop_column("institutions", "branding")
    op.drop_column("institutions", "logo_url")
    op.drop_column("institutions", "contact_email")
    op.drop_column("institutions", "website")
    op.drop_column("institutions", "country")
    op.drop_column("institutions", "state")
    op.drop_column("institutions", "city")
