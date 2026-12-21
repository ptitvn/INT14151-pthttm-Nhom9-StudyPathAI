"""Pydantic v2 request and response schemas."""

from datetime import date, datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


# --- Auth ---
class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=40, pattern=r"^[a-zA-Z0-9_.]{2,40}$")
    email: str = Field(min_length=5, max_length=160)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=120)
    confirm_password: Optional[str] = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        s = v.strip().lower()
        if "@" not in s or "." not in s.split("@")[-1]:
            raise ValueError("Email không hợp lệ.")
        return s

    @field_validator("full_name")
    @classmethod
    def check_name(cls, v: str) -> str:
        s = v.strip()
        if len(s) < 2:
            raise ValueError("Họ tên phải có ít nhất 2 ký tự.")
        return s


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=2, max_length=160)  # username or email
    password: str = Field(min_length=1, max_length=120)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=120)
    new_password: str = Field(min_length=8, max_length=120)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=8, max_length=120)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    university_name: Optional[str] = Field(default=None, max_length=200)
    faculty_name: Optional[str] = Field(default=None, max_length=160)
    major_name: Optional[str] = Field(default=None, max_length=160)
    specialization: Optional[str] = Field(default=None, max_length=160)
    student_code: Optional[str] = Field(default=None, max_length=60)
    admission_year: Optional[int] = Field(default=None, ge=1990, le=2035)
    current_year: Optional[int] = Field(default=None, ge=1, le=8)
    current_term: Optional[str] = Field(default=None, max_length=60)
    education_system: Optional[str] = Field(default=None, max_length=60)
    grade_scale: Optional[Literal["SCALE_4", "SCALE_10", "SCALE_20", "SCALE_100", "LETTER", "CUSTOM"]] = None
    current_gpa: Optional[float] = Field(default=None, ge=0, le=100)
    target_gpa: Optional[float] = Field(default=None, ge=0, le=100)
    learning_goal: Optional[str] = Field(default=None, max_length=1000)
    weekly_study_hours: Optional[float] = Field(default=None, ge=0, le=120)
    available_days: Optional[list[int]] = None
    preferred_time_slot: Optional[str] = Field(default=None, max_length=60)
    onboarding_completed: Optional[bool] = None
    grade_conversion_rule: Optional[dict[str, Any]] = None


# --- Subjects & Topics & Grades ---
class GradeComponentInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    component_type: str = Field(default="CUSTOM", max_length=40)
    weight: float = Field(ge=0, le=100)
    max_score: float = Field(default=10.0, gt=0, le=1000)
    is_final: bool = False


class TopicInput(BaseModel):
    chapter: str = Field(default="Chương 1", max_length=160)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    prerequisite_topic_id: Optional[int] = None
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    estimated_hours: float = Field(default=2.0, gt=0, le=100)
    order_index: int = Field(default=0, ge=0)
    mastery_level: float = Field(default=0.0, ge=0, le=100)
    resources: list[str] = Field(default_factory=list)


class SubjectCreateRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=180)
    major_group: str = Field(default="Môn đại cương", max_length=120)
    major_name: str = Field(default="", max_length=160)
    credits: float = Field(default=3.0, ge=0, le=30)
    term_name: str = Field(default="HK1 2026-2027", max_length=60)
    lecturer_name: str = Field(default="", max_length=120)
    description: str = Field(default="", max_length=2000)
    learning_outcomes: str = Field(default="", max_length=2000)
    grade_scale: Literal["SCALE_4", "SCALE_10", "SCALE_20", "SCALE_100", "LETTER", "CUSTOM"] = "SCALE_10"
    pass_score: float = Field(default=4.0, ge=0, le=100)
    is_shared: bool = False
    resources: list[str] = Field(default_factory=list)
    components: list[GradeComponentInput] = Field(default_factory=list)
    topics: list[TopicInput] = Field(default_factory=list)


class EnrollmentCreateRequest(BaseModel):
    subject_id: int
    term_name: str = Field(default="HK1 2026-2027", max_length=60)
    attempt_number: int = Field(default=1, ge=1)
    is_retake: bool = False
    past_failures: int = Field(default=0, ge=0)  # KHÔNG giới hạn cứng ở 3!
    attendance_rate: Optional[float] = Field(default=None, ge=0, le=100)
    absences: Optional[int] = Field(default=None, ge=0)
    study_hours_per_week: Optional[float] = Field(default=None, ge=0, le=168)
    target_score: Optional[float] = Field(default=None, ge=0, le=100)
    exam_date: Optional[date] = None


class GradeEntryRequest(BaseModel):
    component_id: int
    score: Optional[float] = Field(default=None, ge=0)
    is_expected: bool = False
    note: str = Field(default="", max_length=255)


class EnrollmentUpdateRequest(BaseModel):
    term_name: Optional[str] = Field(default=None, max_length=60)
    status: Optional[Literal["IN_PROGRESS", "COMPLETED", "FAILED", "WITHDRAWN", "ARCHIVED"]] = None
    past_failures: Optional[int] = Field(default=None, ge=0)  # KHÔNG giới hạn cứng ở 3!
    attendance_rate: Optional[float] = Field(default=None, ge=0, le=100)
    absences: Optional[int] = Field(default=None, ge=0)
    study_hours_per_week: Optional[float] = Field(default=None, ge=0, le=168)
    target_score: Optional[float] = Field(default=None, ge=0, le=100)
    exam_date: Optional[date] = None
    progress_percent: Optional[float] = Field(default=None, ge=0, le=100)


# --- AI Assessment (KHÔNG giới hạn cứng failures <= 3!) ---
class AssessmentRequest(BaseModel):
    subject_id: Optional[int] = None
    subject_name: str = Field(min_length=1, max_length=180)
    topic_name: str = Field(default="Tổng hợp", max_length=200)
    g1: float = Field(ge=0, le=100)
    g2: float = Field(ge=0, le=100)
    grade_scale: Literal["SCALE_4", "SCALE_10", "SCALE_20", "SCALE_100"] = "SCALE_10"
    studytime: int = Field(ge=1, le=4, default=2)
    failures: int = Field(ge=0, default=0)  # Số nguyên không âm, hỗ trợ 4, 5, 6, 10+
    absences: Optional[int] = Field(default=0, ge=0)
    attendance_rate: Optional[float] = Field(default=None, ge=0, le=100)
    assignment_completion: Optional[float] = Field(default=None, ge=0, le=100)
    create_plan: bool = True
    duration_days: int = Field(default=30, ge=1, le=365)
    exam_date: Optional[date] = None
    daily_hours: float = Field(default=2.0, gt=0, le=16)


# --- Study Plans & Tasks ---
class StudyPlanCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    assessment_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=200)
    duration_days: int = Field(default=30, ge=1, le=365)
    start_date: Optional[date] = None
    exam_date: Optional[date] = None
    target_score: Optional[float] = Field(default=None, ge=0, le=100)
    daily_hours: float = Field(default=2.0, gt=0, le=16)
    days_per_week: int = Field(default=5, ge=1, le=7)
    busy_days: list[int] = Field(default_factory=list)  # 0=Mon..6=Sun
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] = "HIGH"
    current_level: str = Field(default="Cơ bản", max_length=40)
    topics: list[str] = Field(default_factory=list)


class StudyTaskCreateRequest(BaseModel):
    plan_id: Optional[int] = None
    subject_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(default="", max_length=1000)
    task_type: Literal["STUDY", "REVIEW", "ASSIGNMENT", "QUIZ", "EXAM", "DEADLINE"] = "STUDY"
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] = "MEDIUM"
    scheduled_date: date
    start_time: Optional[str] = Field(default="19:00", max_length=10)
    duration_minutes: int = Field(default=60, ge=5, le=720)


class StudyTaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=220)
    description: Optional[str] = Field(default=None, max_length=1000)
    scheduled_date: Optional[date] = None
    start_time: Optional[str] = Field(default=None, max_length=10)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=720)
    completed: Optional[bool] = None
    priority: Optional[Literal["LOW", "MEDIUM", "HIGH", "URGENT"]] = None
    postpone_days: Optional[int] = Field(default=None, ge=1, le=30)


class StudySessionCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    task_id: Optional[int] = None
    duration_minutes: int = Field(ge=1, le=600)
    mode: Literal["POMODORO", "DEEP_WORK", "REVIEW"] = "POMODORO"
    note: str = Field(default="", max_length=255)


# --- Question Bank & Quizzes ---
class QuestionOptionInput(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    is_correct: bool = False


class QuestionCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    topic_id: Optional[int] = None
    chapter: str = Field(default="Chương 1", max_length=160)
    topic_name: str = Field(default="Tổng hợp", max_length=200)
    content: str = Field(min_length=3, max_length=2000)
    explanation: str = Field(default="", max_length=2000)
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    status: Literal["DRAFT", "PUBLISHED", "ARCHIVED"] = "PUBLISHED"
    options: list[QuestionOptionInput] = Field(min_length=2, max_length=6)


class QuestionBulkActionRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)
    action: Literal["PUBLISH", "ARCHIVE", "DRAFT", "DELETE"]


class SimulatePointInput(BaseModel):
    g1: float = Field(ge=0, le=100)
    g2: float = Field(ge=0, le=100)
    grade_scale: Literal["SCALE_4", "SCALE_10", "SCALE_20", "SCALE_100"] = "SCALE_10"
    studytime: int = Field(ge=1, le=4, default=2)
    failures: int = Field(ge=0, default=0)
    absences: int = Field(ge=0, default=0)


class SimulateRequest(BaseModel):
    subject_name: str = Field(default="Môn học", max_length=180)
    baseline: SimulatePointInput
    simulated: SimulatePointInput


class SaveScenarioRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    subject_name: str = Field(default="Môn học", max_length=180)
    baseline: SimulatePointInput
    simulated: SimulatePointInput


class SupportPlanCreateRequest(BaseModel):
    student_id: int
    title: str = Field(min_length=2, max_length=200)
    goal: str = Field(default="", max_length=1500)
    action_steps: str = Field(default="", max_length=2000)
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] = "HIGH"
    next_review_date: Optional[date] = None


class SupportPlanUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    goal: Optional[str] = Field(default=None, max_length=1500)
    action_steps: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[Literal["LOW", "MEDIUM", "HIGH", "URGENT"]] = None
    status: Optional[Literal["PENDING", "IN_PROGRESS", "MONITORING", "COMPLETED", "CANCELLED"]] = None
    next_review_date: Optional[date] = None
    outcome_note: Optional[str] = Field(default=None, max_length=1500)


class WeakTopicPlanRequest(BaseModel):
    topics: list[str] = Field(min_length=1, max_length=20)
    subject_id: Optional[int] = None
    subject_name: str = Field(default="Ôn tập chủ đề yếu", max_length=180)


class QuizStartRequest(BaseModel):
    subject_id: Optional[int] = None
    topic_name: Optional[str] = None
    difficulty: Optional[Literal["EASY", "MEDIUM", "HARD"]] = None
    question_count: int = Field(default=5, ge=1, le=50)
    time_limit_minutes: int = Field(default=15, ge=1, le=180)
    title: Optional[str] = None


class QuizSubmitRequest(BaseModel):
    answers: dict[str, int]  # {question_id_str: selected_option_id}


# --- Classes & Feedback ---
class ClassCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=180)
    subject_id: Optional[int] = None
    term_name: str = Field(default="HK1 2026-2027", max_length=60)
    university_name: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=1000)


class JoinClassRequest(BaseModel):
    join_code: str = Field(min_length=4, max_length=16)


class AdvisorFeedbackRequest(BaseModel):
    student_id: int
    assessment_id: Optional[int] = None
    content: str = Field(min_length=1, max_length=2000)
    suggested_action: str = Field(default="", max_length=1000)
    task_id: Optional[int] = None
    new_task_title: Optional[str] = Field(default=None, max_length=220)


# --- Admin ---
class AdminUserUpdateRequest(BaseModel):
    role: Optional[Literal["STUDENT", "LECTURER", "ADVISOR", "ADMIN"]] = None
    status: Optional[Literal["ACTIVE", "PENDING", "LOCKED"]] = None


class AdvisorAssignRequest(BaseModel):
    advisor_id: int
    student_id: int
    note: str = Field(default="", max_length=255)


class CatalogItemRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: Optional[str] = Field(default=None, max_length=40)
    group_name: Optional[str] = Field(default=None, max_length=120)
    institution_type: Optional[str] = Field(default="Đại học", max_length=40)
    university_id: Optional[int] = None
