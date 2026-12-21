"""Normalized SQLAlchemy ORM schema for StudyPath AI (32+ tables)."""

from datetime import date, datetime
from typing import Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin, utcnow


# 1. Roles & Users & Auth
class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('STUDENT','LECTURER','ADVISOR','ADMIN')", name="ck_users_role"),
        CheckConstraint("status IN ('ACTIVE','PENDING','LOCKED')", name="ck_users_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(24), default="STUDENT", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    student_profile: Mapped[Optional["StudentProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    lecturer_profile: Mapped[Optional["LecturerProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user_agent: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at: Mapped[float] = mapped_column(Float, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# 2. Multi-University Academic Structure
class University(Base, TimestampMixin):
    __tablename__ = "universities"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    institution_type: Mapped[str] = mapped_column(String(40), default="Đại học", nullable=False)
    country: Mapped[str] = mapped_column(String(60), default="Việt Nam", nullable=False)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Faculty(Base, TimestampMixin):
    __tablename__ = "faculties"
    __table_args__ = (UniqueConstraint("university_id", "normalized_name", name="uq_faculty_uni_name"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    university_id: Mapped[Optional[int]] = mapped_column(ForeignKey("universities.id", ondelete="SET NULL"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)


class Major(Base, TimestampMixin):
    __tablename__ = "majors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    faculty_id: Mapped[Optional[int]] = mapped_column(ForeignKey("faculties.id", ondelete="SET NULL"), nullable=True, index=True)
    group_name: Mapped[str] = mapped_column(String(120), default="Chung", nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    specialization: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)


class AcademicTerm(Base, TimestampMixin):
    __tablename__ = "academic_terms"
    __table_args__ = (UniqueConstraint("code", name="uq_term_code"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


# 3. User Profiles
class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("weekly_study_hours >= 0", name="ck_student_study_hours_nonneg"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    university_id: Mapped[Optional[int]] = mapped_column(ForeignKey("universities.id", ondelete="SET NULL"), nullable=True)
    university_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    faculty_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    major_id: Mapped[Optional[int]] = mapped_column(ForeignKey("majors.id", ondelete="SET NULL"), nullable=True)
    major_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    specialization: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    student_code: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    admission_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_term: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    education_system: Mapped[str] = mapped_column(String(60), default="Chính quy", nullable=False)
    grade_scale: Mapped[str] = mapped_column(String(24), default="SCALE_10", nullable=False)
    current_gpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_gpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    learning_goal: Mapped[str] = mapped_column(Text, default="", nullable=False)
    weekly_study_hours: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    available_days: Mapped[list] = mapped_column(JSON, default=lambda: [1, 2, 3, 4, 5, 6], nullable=False)
    preferred_time_slot: Mapped[str] = mapped_column(String(40), default="Buổi tối (19:00-22:00)", nullable=False)
    grade_conversion_rule: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="student_profile")


class LecturerProfile(Base, TimestampMixin):
    __tablename__ = "lecturer_profiles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    university_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    faculty_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    department: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    title: Mapped[str] = mapped_column(String(80), default="Giảng viên", nullable=False)
    bio: Mapped[str] = mapped_column(Text, default="", nullable=False)

    user: Mapped[User] = relationship(back_populates="lecturer_profile")


# 4. Dynamic Subjects & Topics
class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint("credits >= 0", name="ck_subject_credits_nonneg"),
        CheckConstraint("pass_score >= 0", name="ck_subject_pass_nonneg"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    major_group: Mapped[str] = mapped_column(String(120), default="Môn đại cương", nullable=False, index=True)
    major_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    credits: Mapped[float] = mapped_column(Float, default=3.0, nullable=False)
    term_name: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    lecturer_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    learning_outcomes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    grade_scale: Mapped[str] = mapped_column(String(24), default="SCALE_10", nullable=False)
    pass_score: Mapped[float] = mapped_column(Float, default=4.0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    owner_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    resources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    topics: Mapped[list["SubjectTopic"]] = relationship(
        back_populates="subject", cascade="all, delete-orphan", order_by="SubjectTopic.order_index"
    )
    components: Mapped[list["GradeComponent"]] = relationship(
        back_populates="subject", cascade="all, delete-orphan", order_by="GradeComponent.id"
    )


class SubjectTopic(Base, TimestampMixin):
    __tablename__ = "subject_topics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    chapter: Mapped[str] = mapped_column(String(160), default="Chương 1", nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    prerequisite_topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subject_topics.id", ondelete="SET NULL"), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mastery_level: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    resources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="topics")


# 5. Classes, Members & Advisor Assignments
class Classroom(Base, TimestampMixin):
    __tablename__ = "classes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    join_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    lecturer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    term_name: Mapped[str] = mapped_column(String(60), default="HK1 2026-2027", nullable=False)
    university_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)


class ClassMember(Base, TimestampMixin):
    __tablename__ = "class_members"
    __table_args__ = (
        UniqueConstraint("class_id", "student_id", name="uq_class_student"),
        CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_class_member_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="APPROVED", nullable=False)


class AdvisorAssignment(Base, TimestampMixin):
    __tablename__ = "advisor_assignments"
    __table_args__ = (UniqueConstraint("advisor_id", "student_id", name="uq_advisor_student"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advisor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    note: Mapped[str] = mapped_column(String(255), default="", nullable=False)


# 6. Enrollments & Grades
class Enrollment(Base, TimestampMixin):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("user_id", "subject_id", "attempt_number", name="uq_enrollment_attempt"),
        CheckConstraint("past_failures >= 0", name="ck_enrollment_failures_nonneg"),
        CheckConstraint("attempt_number >= 1", name="ck_enrollment_attempt_pos"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    term_name: Mapped[str] = mapped_column(String(60), default="HK1 2026-2027", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="IN_PROGRESS", nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_retake: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    past_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attendance_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    absences: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    study_hours_per_week: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    exam_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class GradeComponent(Base, TimestampMixin):
    __tablename__ = "grade_components"
    __table_args__ = (
        CheckConstraint("weight >= 0 AND weight <= 100", name="ck_grade_comp_weight"),
        CheckConstraint("max_score > 0", name="ck_grade_comp_max"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    component_type: Mapped[str] = mapped_column(String(40), default="CUSTOM", nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    max_score: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    is_final: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    subject: Mapped[Subject] = relationship(back_populates="components")


class Grade(Base, TimestampMixin):
    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("enrollment_id", "component_id", name="uq_grade_enrollment_comp"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id", ondelete="CASCADE"), nullable=False, index=True)
    component_id: Mapped[int] = mapped_column(ForeignKey("grade_components.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_expected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    note: Mapped[str] = mapped_column(String(255), default="", nullable=False)


# 7. Study Goals, Personalized Plans, Tasks & Study Sessions
class StudyGoal(Base, TimestampMixin):
    __tablename__ = "study_goals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    target_gpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    weekly_hours: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)


class StudyPlan(Base, TimestampMixin):
    __tablename__ = "study_plans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    assessment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("assessments.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    exam_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    target_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    daily_hours: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    days_per_week: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    busy_days: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)
    current_level: Mapped[str] = mapped_column(String(40), default="Cơ bản", nullable=False)
    is_feasible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    feasibility_warning: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    tasks: Mapped[list["StudyTask"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="StudyTask.scheduled_date"
    )


class StudyTask(Base, TimestampMixin):
    __tablename__ = "study_tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("study_plans.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subject_topics.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), default="STUDY", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    postponed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    week_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    advisor_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    plan: Mapped[Optional[StudyPlan]] = relationship(back_populates="tasks")


class StudySessionLog(Base, TimestampMixin):
    __tablename__ = "study_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    task_id: Mapped[Optional[int]] = mapped_column(ForeignKey("study_tasks.id", ondelete="SET NULL"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    mode: Mapped[str] = mapped_column(String(24), default="POMODORO", nullable=False)
    note: Mapped[str] = mapped_column(String(255), default="", nullable=False)


# 8. Assessments, ML Predictions & Recommendations
class Assessment(Base, TimestampMixin):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("failures >= 0", name="ck_assessment_failures_nonneg"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    subject_name: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    topic_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    g1: Mapped[float] = mapped_column(Float, nullable=False)
    g2: Mapped[float] = mapped_column(Float, nullable=False)
    grade_scale: Mapped[str] = mapped_column(String(24), default="SCALE_10", nullable=False)
    studytime: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    absences: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    attendance_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    assignment_completion: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    extra_features: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    analysis_type: Mapped[str] = mapped_column(String(40), default="ML_UCI", nullable=False)
    out_of_distribution: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    strengths: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    factors: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    advisor_note: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Prediction(Base, TimestampMixin):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)
    probability_at_risk: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_label: Mapped[int] = mapped_column(Integer, nullable=False)
    inference_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    ood_flags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), default="ACTION", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    source: Mapped[str] = mapped_column(String(40), default="RULE_BASED", nullable=False)


# 9. Question Bank & Quizzes
class Question(Base, TimestampMixin):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("difficulty IN ('EASY','MEDIUM','HARD')", name="ck_question_diff"),
        CheckConstraint("status IN ('DRAFT','PUBLISHED','ARCHIVED')", name="ck_question_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subject_topics.id", ondelete="SET NULL"), nullable=True, index=True)
    chapter: Mapped[str] = mapped_column(String(160), default="Chương 1", nullable=False)
    topic_name: Mapped[str] = mapped_column(String(200), default="Tổng hợp", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="PUBLISHED", nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    embedding: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    options: Mapped[list["QuestionOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="QuestionOption.order_index"
    )


class QuestionOption(Base):
    __tablename__ = "question_options"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    question: Mapped[Question] = relationship(back_populates="options")


class Quiz(Base, TimestampMixin):
    __tablename__ = "quizzes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    class_id: Mapped[Optional[int]] = mapped_column(ForeignKey("classes.id", ondelete="SET NULL"), nullable=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    difficulty: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    question_count: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    question_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class QuizAttempt(Base, TimestampMixin):
    __tablename__ = "quiz_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quiz_id: Mapped[Optional[int]] = mapped_column(ForeignKey("quizzes.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[Optional[int]] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), default="Bài kiểm tra", nullable=False)
    question_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    weak_topics: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="IN_PROGRESS", nullable=False)


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    selected_option_id: Mapped[Optional[int]] = mapped_column(ForeignKey("question_options.id", ondelete="SET NULL"), nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    question_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


# 10. Notifications, Feedback & Audit Logs
class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="INFO", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    link: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class Feedback(Base, TimestampMixin):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    assessment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("assessments.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(32), default="ADVISOR", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="OPEN", nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_username: Mapped[str] = mapped_column(String(60), default="system", nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    resource_id: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    detail: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


# 11. MLOps Metadata Tables
class DatasetRecord(Base, TimestampMixin):
    __tablename__ = "datasets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    source_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    license: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    feature_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sha256: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    limitations: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ModelVersion(Base, TimestampMixin):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(120), default="UCI Student Performance (Math)", nullable=False)
    train_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    test_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    artifact_path: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class TrainingRun(Base, TimestampMixin):
    __tablename__ = "training_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(24), default="QUEUED", nullable=False, index=True)
    triggered_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    dataset_name: Mapped[str] = mapped_column(String(120), default="student-mat.csv", nullable=False)
    result_version: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    selected_model: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ModelMetric(Base, TimestampMixin):
    __tablename__ = "model_metrics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    algorithm_name: Mapped[str] = mapped_column(String(80), nullable=False)
    cv_f1: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    f1: Mapped[float] = mapped_column(Float, nullable=False)
    roc_auc: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    train_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    inference_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confusion_matrix: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class SystemSetting(Base, TimestampMixin):
    __tablename__ = "system_settings"
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)


# 12. v2.1: Advisor Support Plans & What-If Simulation Scenarios
class SupportPlan(Base, TimestampMixin):
    __tablename__ = "support_plans"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING','IN_PROGRESS','MONITORING','COMPLETED','CANCELLED')",
            name="ck_support_plan_status",
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advisor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    goal: Mapped[str] = mapped_column(Text, default="", nullable=False)
    action_steps: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="HIGH", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="PENDING", nullable=False, index=True)
    baseline_risk: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_risk: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    next_review_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    outcome_note: Mapped[str] = mapped_column(Text, default="", nullable=False)


class SimulationScenario(Base, TimestampMixin):
    __tablename__ = "simulation_scenarios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    subject_name: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    baseline_input: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    simulated_input: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    baseline_risk: Mapped[float] = mapped_column(Float, nullable=False)
    simulated_risk: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), default="", nullable=False)
