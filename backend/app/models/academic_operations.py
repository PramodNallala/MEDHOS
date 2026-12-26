import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, Time, UniqueConstraint, func, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FacultyProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "faculty_profiles"
    __table_args__ = (
        UniqueConstraint("institution_id", "user_id", name="uq_faculty_institution_user"),
        UniqueConstraint("institution_id", "employee_number", name="uq_faculty_employee_number"),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    employee_number: Mapped[str] = mapped_column(String(50), nullable=False)
    designation: Mapped[str | None] = mapped_column(String(100))
    specialization: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")


class Subject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("institution_id", "code", name="uq_subject_institution_code"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    program_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("programs.id", ondelete="RESTRICT"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    credits: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False, default=0)
    subject_type: Mapped[str] = mapped_column(String(30), nullable=False, default="theory")


class FacultyAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "faculty_assignments"
    __table_args__ = (UniqueConstraint("faculty_profile_id", "subject_id", "section_id", "academic_year_id", name="uq_faculty_subject_section_year"),)

    faculty_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    assignment_role: Mapped[str] = mapped_column(String(30), nullable=False, default="subject_faculty")


class SectionMentorAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "section_mentor_assignments"
    __table_args__ = (
        Index(
            "uq_section_active_mentor_role",
            "section_id", "academic_year_id", "assignment_role",
            unique=True,
            postgresql_where=text("ends_on IS NULL"),
        ),
    )

    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    faculty_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    assignment_role: Mapped[str] = mapped_column(String(30), nullable=False, default="mentor")
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date | None] = mapped_column(Date)


class AttendanceSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        UniqueConstraint("section_id", "subject_id", "session_date", "period_number", name="uq_attendance_section_subject_slot"),
        CheckConstraint("period_number > 0", name="period_number_positive"),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    faculty_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    period_number: Mapped[int] = mapped_column(Integer, nullable=False)
    topic: Mapped[str | None] = mapped_column(String(240))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AttendanceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("session_id", "student_enrollment_id", name="uq_attendance_session_student"),
        CheckConstraint("status IN ('present', 'absent', 'late', 'excused')", name="attendance_status_valid"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("attendance_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    marked_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    marked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AttendanceCorrection(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "attendance_corrections"

    attendance_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("attendance_records.id", ondelete="RESTRICT"), nullable=False, index=True)
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    previous_status: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_status: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    review_note: Mapped[str | None] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Examination(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "examinations"
    __table_args__ = (CheckConstraint("maximum_marks > 0", name="maximum_marks_positive"),)

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    exam_type: Mapped[str] = mapped_column(String(40), nullable=False)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    maximum_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    weight_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=100)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="scheduled")


class ExaminationResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "examination_results"
    __table_args__ = (
        UniqueConstraint("examination_id", "student_enrollment_id", name="uq_exam_result_student"),
        CheckConstraint("marks_obtained >= 0", name="marks_nonnegative"),
    )

    examination_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("examinations.id", ondelete="RESTRICT"), nullable=False, index=True)
    student_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("student_enrollments.id", ondelete="RESTRICT"), nullable=False, index=True)
    marks_obtained: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(8))
    remarks: Mapped[str | None] = mapped_column(String(500))
    evaluated_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class TimetableSlot(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "timetable_slots"
    __table_args__ = (
        CheckConstraint("day_of_week BETWEEN 1 AND 7", name="timetable_day_of_week_valid"),
        CheckConstraint("period_number > 0", name="timetable_period_number_positive"),
        CheckConstraint("ends_at > starts_at", name="timetable_time_range_valid"),
        Index(
            "uq_timetable_section_slot_active",
            "section_id", "academic_year_id", "day_of_week", "period_number",
            unique=True,
            postgresql_where=text("status = 'scheduled'"),
        ),
        Index(
            "uq_timetable_faculty_slot_active",
            "faculty_profile_id", "academic_year_id", "day_of_week", "period_number",
            unique=True,
            postgresql_where=text("status = 'scheduled'"),
        ),
        Index(
            "uq_timetable_room_slot_active",
            "institution_id", "room_name", "academic_year_id", "day_of_week", "period_number",
            unique=True,
            postgresql_where=text("status = 'scheduled' AND room_name IS NOT NULL"),
        ),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    faculty_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculty_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    period_number: Mapped[int] = mapped_column(Integer, nullable=False)
    starts_at: Mapped[time] = mapped_column(Time, nullable=False)
    ends_at: Mapped[time] = mapped_column(Time, nullable=False)
    room_name: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
