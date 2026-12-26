"""Institution fee structures, invoices, payments, receipts and reconciliation."""

from alembic import op
import sqlalchemy as sa

revision = "0004_finance"
down_revision = "0003_academic_ops"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fee_categories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("is_refundable", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "code", name="uq_fee_category_institution_code"),
    )
    op.create_index("ix_fee_categories_institution_id", "fee_categories", ["institution_id"])

    op.create_table(
        "fee_structures",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("category_id", sa.Uuid(), sa.ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("academic_year_id", sa.Uuid(), sa.ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("program_id", sa.Uuid(), sa.ForeignKey("programs.id", ondelete="RESTRICT")),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("frequency", sa.String(24), nullable=False, server_default="one_time"),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount >= 0", name="ck_fee_structures_fee_structure_amount_nonnegative"),
    )
    for col in ("institution_id", "category_id", "academic_year_id", "program_id"):
        op.create_index(f"ix_fee_structures_{col}", "fee_structures", [col])

    op.create_table(
        "student_concessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_enrollment_id", sa.Uuid(), sa.ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("fee_category_id", sa.Uuid(), sa.ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("approval_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("requested_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("approved_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount >= 0", name="ck_student_concessions_concession_amount_nonnegative"),
    )
    for col in ("student_enrollment_id", "fee_category_id"):
        op.create_index(f"ix_student_concessions_{col}", "student_concessions", [col])

    op.create_table(
        "fee_invoices",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("student_enrollment_id", sa.Uuid(), sa.ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invoice_number", sa.String(60), nullable=False),
        sa.Column("issued_on", sa.Date(), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_total", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("subtotal >= 0 AND discount_total >= 0 AND total_amount >= 0 AND amount_paid >= 0", name="ck_fee_invoices_invoice_amounts_nonnegative"),
        sa.UniqueConstraint("institution_id", "invoice_number", name="uq_invoice_institution_number"),
    )
    for col in ("institution_id", "student_enrollment_id", "due_on"):
        op.create_index(f"ix_fee_invoices_{col}", "fee_invoices", [col])

    op.create_table(
        "fee_invoice_lines",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("invoice_id", sa.Uuid(), sa.ForeignKey("fee_invoices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fee_category_id", sa.Uuid(), sa.ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("fee_structure_id", sa.Uuid(), sa.ForeignKey("fee_structures.id", ondelete="RESTRICT")),
        sa.Column("description", sa.String(240), nullable=False),
        sa.Column("quantity", sa.Numeric(8, 2), nullable=False, server_default="1"),
        sa.Column("unit_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("quantity > 0 AND unit_amount >= 0 AND line_total >= 0", name="ck_fee_invoice_lines_line_values_valid"),
    )
    for col in ("invoice_id", "fee_category_id", "fee_structure_id"):
        op.create_index(f"ix_fee_invoice_lines_{col}", "fee_invoice_lines", [col])

    op.create_table(
        "fee_payments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("student_enrollment_id", sa.Uuid(), sa.ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("provider", sa.String(60)),
        sa.Column("provider_reference", sa.String(180), unique=True),
        sa.Column("idempotency_key", sa.String(100), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("recorded_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_fee_payments_payment_amount_positive"),
        sa.UniqueConstraint("institution_id", "idempotency_key", name="uq_payment_institution_idempotency"),
    )
    for col in ("institution_id", "student_enrollment_id"):
        op.create_index(f"ix_fee_payments_{col}", "fee_payments", [col])

    op.create_table(
        "fee_payment_allocations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("payment_id", sa.Uuid(), sa.ForeignKey("fee_payments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invoice_id", sa.Uuid(), sa.ForeignKey("fee_invoices.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("allocated_amount > 0", name="ck_fee_payment_allocations_allocation_amount_positive"),
    )
    op.create_index("ix_fee_payment_allocations_payment_id", "fee_payment_allocations", ["payment_id"])
    op.create_index("ix_fee_payment_allocations_invoice_id", "fee_payment_allocations", ["invoice_id"])

    op.create_table(
        "fee_receipts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_id", sa.Uuid(), sa.ForeignKey("fee_payments.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("receipt_number", sa.String(60), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("document_key", sa.String(500)),
        sa.UniqueConstraint("institution_id", "receipt_number", name="uq_receipt_institution_number"),
    )
    op.create_index("ix_fee_receipts_institution_id", "fee_receipts", ["institution_id"])

    op.create_table(
        "payment_reconciliation_batches",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("institution_id", sa.Uuid(), sa.ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider", sa.String(60), nullable=False),
        sa.Column("source_file_key", sa.String(500)),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(24), nullable=False, server_default="processing"),
        sa.Column("summary", sa.Text()),
    )
    op.create_index("ix_payment_reconciliation_batches_institution_id", "payment_reconciliation_batches", ["institution_id"])

    op.create_table(
        "payment_reconciliation_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("batch_id", sa.Uuid(), sa.ForeignKey("payment_reconciliation_batches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("payment_id", sa.Uuid(), sa.ForeignKey("fee_payments.id", ondelete="RESTRICT")),
        sa.Column("provider_reference", sa.String(180), nullable=False),
        sa.Column("reported_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("result", sa.String(24), nullable=False, server_default="unmatched"),
        sa.Column("discrepancy_note", sa.Text()),
        sa.UniqueConstraint("batch_id", "provider_reference", name="uq_reconciliation_batch_reference"),
    )
    op.create_index("ix_payment_reconciliation_items_batch_id", "payment_reconciliation_items", ["batch_id"])
    op.create_index("ix_payment_reconciliation_items_payment_id", "payment_reconciliation_items", ["payment_id"])


def downgrade() -> None:
    op.drop_table("payment_reconciliation_items")
    op.drop_table("payment_reconciliation_batches")
    op.drop_table("fee_receipts")
    op.drop_table("fee_payment_allocations")
    op.drop_table("fee_payments")
    op.drop_table("fee_invoice_lines")
    op.drop_table("fee_invoices")
    op.drop_table("student_concessions")
    op.drop_table("fee_structures")
    op.drop_table("fee_categories")
