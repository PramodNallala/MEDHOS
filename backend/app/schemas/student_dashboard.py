"""Response contracts for the authenticated student's academic dashboard."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class StudentIdentity(BaseModel):
    full_name: str
    email: str
    student_number: str
    institution_id: str
    program: str
    department: str
    academic_year: str
    semester_number: int | None = None
    section: str | None = None


class AttendanceSummary(BaseModel):
    total_sessions: int
    present: int
    late: int
    absent: int
    excused: int
    attendance_percentage: Decimal


class SubjectAttendance(BaseModel):
    subject_code: str
    subject_name: str
    total_sessions: int
    present: int
    late: int
    absent: int
    excused: int
    attendance_percentage: Decimal


class PublishedResult(BaseModel):
    examination_title: str
    exam_type: str
    exam_date: date
    subject_code: str
    subject_name: str
    marks_obtained: Decimal
    maximum_marks: Decimal
    percentage: Decimal
    grade: str | None = None
    remarks: str | None = None


class FeeInvoiceSummary(BaseModel):
    invoice_number: str
    issued_on: date
    due_on: date
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    currency: str
    attendance_threshold_percentage: Decimal
    attendance_alerts: list[AttendanceAlert]
    performance_summary: AcademicPerformanceSummary
    improvement_recommendations: list[str]
    status: str


class PaymentSummary(BaseModel):
    amount: Decimal
    currency: str
    payment_method: str
    status: str
    paid_at: datetime | None = None
    receipt_number: str | None = None


class StudentDashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    student: StudentIdentity
    attendance: AttendanceSummary
    subject_attendance: list[SubjectAttendance]
    published_results: list[PublishedResult]
    fee_invoices: list[FeeInvoiceSummary]
    recent_payments: list[PaymentSummary]
    outstanding_balance: Decimal
    currency: str


class AttendanceAlert(BaseModel):
    scope: str
    subject_code: str | None = None
    attendance_percentage: Decimal
    threshold_percentage: Decimal
    additional_classes_needed: int
    severity: str


class AcademicPerformanceSummary(BaseModel):
    published_exams: int
    average_percentage: Decimal | None = None
    latest_percentage: Decimal | None = None
    trend: str


