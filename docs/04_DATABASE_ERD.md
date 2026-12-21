# 04 · Thiết kế Cơ sở dữ liệu & ERD (38 bảng)

Hệ thống sử dụng **PostgreSQL 17 + pgvector** (Full System) và hỗ trợ **SQLite** (Quick Demo). Schema được quản lý hoàn toàn bằng **Alembic** (`backend/migrations/`).

```mermaid
erDiagram
    users ||--o| student_profiles : has
    users ||--o| lecturer_profiles : has
    users ||--o{ user_sessions : owns
    users ||--o{ password_reset_tokens : requests
    users ||--o{ notifications : receives
    users ||--o{ audit_logs : triggers

    universities ||--o{ faculties : contains
    universities ||--o{ student_profiles : attends
    faculties ||--o{ majors : groups
    majors ||--o{ student_profiles : studies

    subjects ||--o{ subject_topics : has
    subjects ||--o{ grade_components : defines
    subjects ||--o{ enrollments : enrolled_in
    users ||--o{ enrollments : takes
    enrollments ||--o{ grades : stores
    grade_components ||--o{ grades : scores

    users ||--o{ classes : teaches
    classes ||--o{ class_members : contains
    users ||--o{ class_members : joins
    users ||--o{ advisor_assignments : advises

    users ||--o{ assessments : submits
    assessments ||--o{ predictions : logs
    assessments ||--o{ recommendations : generates
    assessments ||--o{ study_plans : informs
    study_plans ||--o{ study_tasks : schedules
    users ||--o{ study_sessions : tracks

    subjects ||--o{ questions : has
    questions ||--o{ question_options : offers
    users ||--o{ quiz_attempts : takes
    quiz_attempts ||--o{ quiz_answers : records

    model_versions ||--o{ model_metrics : evaluates
    datasets ||--o{ training_runs : feeds
```

## Backup và Restore PostgreSQL
```bash
# Backup
docker compose exec db pg_dump -U study study > backup_study.sql
# Restore
cat backup_study.sql | docker compose exec -T db psql -U study -d study
```
