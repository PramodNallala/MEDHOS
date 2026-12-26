"""Read-only, institution-scoped academic dashboard for the signed-in student."""
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.learning.academic_intelligence import (
    DEFAULT_ATTENDANCE_THRESHOLD, attendance_risk, build_improvement_recommendations,
    performance_summary,
)
from app.models.academics import (
    AcademicYear, Department, Program, Section, Semester, StudentEnrollment,
    StudentProfile,
)
from app.models.academic_operations import (
    AttendanceRecord, AttendanceSession, Examination, ExaminationResult, Subject,
)
from app.models.finance import FeeInvoice, FeePayment, FeeReceipt
from app.models.user import User


def _attendance_percentage(present: int, late: int, absent: int, excused: int) -> Decimal:
    """Count present and late as attended; exclude excused sessions from the denominator."""
    denominator = present + late + absent
    if denominator == 0:
        return Decimal("0.00")
    return (Decimal(present + late) * Decimal("100") / Decimal(denominator)).quantize(
        Decimal("0.01")
    )


async def _get_enrollment_context(
    session: AsyncSession, user_id: UUID, institution_id: UUID
):
    row = await session.execute(
        select(
            User.full_name,
            User.email,
            StudentEnrollment.id,
            StudentEnrollment.section_id,
            StudentEnrollment.student_number,
            StudentEnrollment.institution_id,
            Program.name.label("program_name"),
            Department.name.label("department_name"),
            AcademicYear.name.label("academic_year_name"),
            Semester.number.label("semester_number"),
            Section.name.label("section_name"),
        )
        .join(StudentProfile, StudentProfile.user_id == User.id)
        .join(
            StudentEnrollment,
            StudentEnrollment.student_profile_id == StudentProfile.id,
        )
        .join(Program, Program.id == StudentEnrollment.program_id)
        .join(Department, Department.id == Program.department_id)
        .join(AcademicYear, AcademicYear.id == StudentEnrollment.academic_year_id)
        .outerjoin(Section, Section.id == StudentEnrollment.section_id)
        .outerjoin(
            Semester,
            and_(
                Semester.id == Section.semester_id,
                Semester.program_id == Program.id,
                Semester.academic_year_id == StudentEnrollment.academic_year_id,
            ),
        )
        .where(
            Department.institution_id == institution_id,
            AcademicYear.institution_id == institution_id,
            User.id == user_id,
            StudentEnrollment.institution_id == institution_id,
            StudentEnrollment.enrollment_status == "active",
        )
        .limit(2)
    )
    rows = row.all()
    if not rows:
        raise HTTPException(status_code=404, detail="No active student enrollment found for this institution")
    if len(rows) > 1:
        raise HTTPException(
            status_code=409,
            detail="Multiple active enrollments found; contact your institution administrator",
        )
    return rows[0]


async def get_student_dashboard(
    session: AsyncSession, user: User, institution_id: UUID
) -> dict:
    enrollment = await _get_enrollment_context(session, user.id, institution_id)
    enrollment_id = enrollment.id

    attendance_rows = await session.execute(
        select(
            AttendanceRecord.status,
            func.count(AttendanceRecord.id).label("count"),
        )
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .where(
            AttendanceRecord.student_enrollment_id == enrollment_id,
            AttendanceSession.institution_id == institution_id,
            AttendanceSession.section_id == enrollment.section_id,
            AttendanceSession.status == "locked",
        )
        .group_by(AttendanceRecord.status)
    )
    counts = {status: int(count) for status, count in attendance_rows.all()}
    present, late = counts.get("present", 0), counts.get("late", 0)
    absent, excused = counts.get("absent", 0), counts.get("excused", 0)
    attendance_total = present + late + absent + excused
    attendance = {
        "total_sessions": attendance_total,
        "present": present,
        "late": late,
        "absent": absent,
        "excused": excused,
        "attendance_percentage": _attendance_percentage(present, late, absent, excused),
    }

    subject_rows = await session.execute(
        select(
            Subject.code,
            Subject.name,
            func.sum(case((AttendanceRecord.status == "present", 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == "late", 1), else_=0)).label("late"),
            func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == "excused", 1), else_=0)).label("excused"),
        )
        .join(AttendanceSession, AttendanceSession.subject_id == Subject.id)
        .join(AttendanceRecord, AttendanceRecord.session_id == AttendanceSession.id)
        .where(
            AttendanceRecord.student_enrollment_id == enrollment_id,
            AttendanceSession.institution_id == institution_id,
            AttendanceSession.section_id == enrollment.section_id,
            Subject.institution_id == institution_id,
            AttendanceSession.status == "locked",
        )
        .group_by(Subject.code, Subject.name)
        .order_by(Subject.code)
    )
    subject_attendance = []
    for code, name, p, l, a, e in subject_rows.all():
        p, l, a, e = int(p or 0), int(l or 0), int(a or 0), int(e or 0)
        subject_attendance.append({
            "subject_code": code,
            "subject_name": name,
            "total_sessions": p + l + a + e,
            "present": p,
            "late": l,
            "absent": a,
            "excused": e,
            "attendance_percentage": _attendance_percentage(p, l, a, e),
        })

    result_rows = await session.execute(
        select(
            Examination.title,
            Examination.exam_type,
            Examination.exam_date,
            Subject.code,
            Subject.name,
            ExaminationResult.marks_obtained,
            Examination.maximum_marks,
            ExaminationResult.grade,
            ExaminationResult.remarks,
        )
        .join(Examination, Examination.id == ExaminationResult.examination_id)
        .join(Subject, Subject.id == Examination.subject_id)
        .where(
            ExaminationResult.student_enrollment_id == enrollment_id,
            ExaminationResult.published.is_(True),
            Examination.institution_id == institution_id,
            Examination.section_id == enrollment.section_id,
            Subject.institution_id == institution_id,
        )
        .order_by(Examination.exam_date.desc())
        .limit(20)
    )
    published_results = []
    for title, exam_type, exam_date, code, name, marks, maximum, grade, remarks in result_rows.all():
        percentage = (Decimal(marks) * Decimal("100") / Decimal(maximum)).quantize(Decimal("0.01"))
        published_results.append({
            "examination_title": title,
            "exam_type": exam_type,
            "exam_date": exam_date,
            "subject_code": code,
            "subject_name": name,
            "marks_obtained": marks,
            "maximum_marks": maximum,
            "percentage": percentage,
            "grade": grade,
            "remarks": remarks,
        })

    invoice_rows = await session.execute(
        select(
            FeeInvoice.invoice_number, FeeInvoice.issued_on, FeeInvoice.due_on,
            FeeInvoice.total_amount, FeeInvoice.amount_paid, FeeInvoice.currency,
            FeeInvoice.status,
        )
        .where(
            FeeInvoice.student_enrollment_id == enrollment_id,
            FeeInvoice.institution_id == institution_id,
            FeeInvoice.status.notin_([ "draft", "void", "cancelled" ]),
        )
        .order_by(FeeInvoice.due_on.desc())
    )
    fee_invoices = []
    outstanding_by_currency: dict[str, Decimal] = {}
    for number, issued, due, total, paid, currency, status in invoice_rows.all():
        balance = max(Decimal(total) - Decimal(paid), Decimal("0.00"))
        outstanding_by_currency[currency] = outstanding_by_currency.get(currency, Decimal("0.00")) + balance
        fee_invoices.append({
            "invoice_number": number, "issued_on": issued, "due_on": due,
            "total_amount": total, "amount_paid": paid, "balance_due": balance,
            "currency": currency, "status": status,
        })

    payment_rows = await session.execute(
        select(
            FeePayment.amount, FeePayment.currency, FeePayment.payment_method,
            FeePayment.status, FeePayment.paid_at, FeeReceipt.receipt_number,
        )
        .outerjoin(
            FeeReceipt,
            and_(
                FeeReceipt.payment_id == FeePayment.id,
                FeeReceipt.institution_id == institution_id,
            ),
        )
        .where(
            FeePayment.student_enrollment_id == enrollment_id,
            FeePayment.institution_id == institution_id,
        )
        .order_by(FeePayment.created_at.desc())
        .limit(10)
    )
    recent_payments = [
        {
            "amount": amount, "currency": currency, "payment_method": method,
            "status": status, "paid_at": paid_at, "receipt_number": receipt,
        }
        for amount, currency, method, status, paid_at, receipt in payment_rows.all()
    ]

    attendance_alerts = []
    overall_alert = attendance_risk(
        present + late, absent, scope="overall",
        threshold=DEFAULT_ATTENDANCE_THRESHOLD,
    )
    if overall_alert:
        attendance_alerts.append(overall_alert)
    for subject in subject_attendance:
        alert = attendance_risk(
            subject["present"] + subject["late"],
            subject["absent"],
            scope="subject",
            subject_code=subject["subject_code"],
            threshold=DEFAULT_ATTENDANCE_THRESHOLD,
        )
        if alert:
            attendance_alerts.append(alert)

    academic_performance = performance_summary(
        [result["percentage"] for result in published_results]
    )
    improvement_recommendations = build_improvement_recommendations(
        attendance_alerts, academic_performance
    )

    currencies = set(outstanding_by_currency)
    if len(currencies) > 1:
        # Do not silently add unlike currencies together.
        outstanding_balance = Decimal("0.00")
        display_currency = "MULTI"
    else:
        display_currency = next(iter(currencies), "INR")
        outstanding_balance = outstanding_by_currency.get(display_currency, Decimal("0.00"))

    return {
        "student": {
            "full_name": enrollment.full_name,
            "email": enrollment.email,
            "student_number": enrollment.student_number,
            "institution_id": str(enrollment.institution_id),
            "program": enrollment.program_name,
            "department": enrollment.department_name,
            "academic_year": enrollment.academic_year_name,
            "semester_number": enrollment.semester_number,
            "section": enrollment.section_name,
        },
        "attendance": attendance,
        "subject_attendance": subject_attendance,
        "published_results": published_results,
        "fee_invoices": fee_invoices,
        "recent_payments": recent_payments,
        "outstanding_balance": outstanding_balance,
        "currency": display_currency,
        "attendance_threshold_percentage": DEFAULT_ATTENDANCE_THRESHOLD,
        "attendance_alerts": attendance_alerts,
        "performance_summary": academic_performance,
        "improvement_recommendations": improvement_recommendations,
    }
