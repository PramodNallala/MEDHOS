import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FeeCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_categories"
    __table_args__ = (UniqueConstraint("institution_id", "code", name="uq_fee_category_institution_code"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_refundable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")


class FeeStructure(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_structures"
    __table_args__ = (CheckConstraint("amount >= 0", name="fee_structure_amount_nonnegative"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    program_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("programs.id", ondelete="RESTRICT"), index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    frequency: Mapped[str] = mapped_column(String(24), nullable=False, default="one_time")
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")


class StudentConcession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "student_concessions"
    __table_args__ = (CheckConstraint("amount >= 0", name="concession_amount_nonnegative"),)

    student_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False, index=True)
    fee_category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FeeInvoice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_invoices"
    __table_args__ = (
        CheckConstraint("subtotal >= 0 AND discount_total >= 0 AND total_amount >= 0 AND amount_paid >= 0", name="invoice_amounts_nonnegative"),
        UniqueConstraint("institution_id", "invoice_number", name="uq_invoice_institution_number"),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    student_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False, index=True)
    invoice_number: Mapped[str] = mapped_column(String(60), nullable=False)
    issued_on: Mapped[date] = mapped_column(Date, nullable=False)
    due_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    notes: Mapped[str | None] = mapped_column(Text)


class FeeInvoiceLine(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "fee_invoice_lines"

    invoice_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    fee_category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    fee_structure_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("fee_structures.id", ondelete="RESTRICT"), index=True)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=1)
    unit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class FeePayment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fee_payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="payment_amount_positive"),
        UniqueConstraint("institution_id", "idempotency_key", name="uq_payment_institution_idempotency"),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    student_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False)
    provider: Mapped[str | None] = mapped_column(String(60))
    provider_reference: Mapped[str | None] = mapped_column(String(180), unique=True)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recorded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))


class FeePaymentAllocation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "fee_payment_allocations"
    __table_args__ = (CheckConstraint("allocated_amount > 0", name="allocation_amount_positive"),)

    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_payments.id", ondelete="RESTRICT"), nullable=False, index=True)
    invoice_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_invoices.id", ondelete="RESTRICT"), nullable=False, index=True)
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class FeeReceipt(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "fee_receipts"
    __table_args__ = (UniqueConstraint("institution_id", "receipt_number", name="uq_receipt_institution_number"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fee_payments.id", ondelete="RESTRICT"), unique=True, nullable=False)
    receipt_number: Mapped[str] = mapped_column(String(60), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    document_key: Mapped[str | None] = mapped_column(String(500))


class PaymentReconciliationBatch(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "payment_reconciliation_batches"

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(60), nullable=False)
    source_file_key: Mapped[str | None] = mapped_column(String(500))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="processing")
    summary: Mapped[str | None] = mapped_column(Text)


class PaymentReconciliationItem(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "payment_reconciliation_items"
    __table_args__ = (UniqueConstraint("batch_id", "provider_reference", name="uq_reconciliation_batch_reference"),)

    batch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payment_reconciliation_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("fee_payments.id", ondelete="RESTRICT"), index=True)
    provider_reference: Mapped[str] = mapped_column(String(180), nullable=False)
    reported_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    result: Mapped[str] = mapped_column(String(24), nullable=False, default="unmatched")
    discrepancy_note: Mapped[str | None] = mapped_column(Text)
