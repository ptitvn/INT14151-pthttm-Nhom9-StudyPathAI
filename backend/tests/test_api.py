"""Comprehensive Backend & ML Integration Test Suite (Pytest)."""

import os
import secrets
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

_tmp = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(_tmp.name) / 'test_study.db').as_posix()}")
os.environ.setdefault("DEMO", "1")
os.environ.setdefault("PGVECTOR", "0")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "machine-learning"))

from app.main import app  # noqa: E402
from inference.predictor import load_active_model, predict_risk  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app, headers={"x-study": "1"}) as c:
        yield c


def _login(c: TestClient, identifier: str, password: str = "Study@123"):
    return c.post("/api/auth/login", json={"identifier": identifier, "password": password})


def test_health_and_ml_models(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"] is True

    report, _ = load_active_model()
    assert len(report["rows"]) == 4
    best_by_cv = max(report["rows"], key=lambda x: x["cv"])["name"]
    assert report["best"] == best_by_cv
    assert "G3" not in report["features"]
    for row in report["rows"]:
        assert row["cv"] > 0.65
        assert 0.0 <= row["roc_auc"] <= 1.0
        assert sum(map(sum, row["matrix"])) == report["test"]


def test_failures_no_hard_cap_and_ood_detection():
    for val in (0, 3, 5, 10):
        res = predict_risk(12, 10, 2, failures=val, absences=2)
        assert 0.0 <= res["risk_score"] <= 100.0
        if val > 3:
            assert res["out_of_distribution"] is True
            assert any("ngoài phạm vi" in w for w in res["warnings"])
        else:
            assert not any("failures=" in f for f in res["ood_flags"])


def test_seed_catalog_50_plus_subjects(client: TestClient):
    assert _login(client, "sinhvien").status_code == 200
    subs = client.get("/api/subjects?scope=shared").json()
    assert len(subs) >= 50
    groups = {s["major_group"] for s in subs}
    assert len(groups) >= 12


def test_register_onboarding_custom_uni_and_isolation(client: TestClient):
    # Create student A
    u1 = f"sva_{secrets.token_hex(3)}"
    r = client.post("/api/auth/register", json={
        "username": u1, "email": f"{u1}@test.local", "full_name": "Sinh viên A", "password": "Password@123"
    })
    assert r.status_code == 200 and r.json()["pending_approval"] is False

    # Empty dashboard state for new student
    dash = client.get("/api/student/dashboard").json()
    assert dash["summary"]["total_subjects"] == 0
    assert dash["summary"]["current_gpa_4"] is None

    # Onboarding with university that does not exist yet
    custom_uni = f"Đại học Tự Nhập {secrets.token_hex(2)}"
    p_res = client.put("/api/auth/profile", json={
        "university_name": custom_uni,
        "major_name": "Ngành Tự Nhập Mới",
        "grade_scale": "SCALE_10",
        "target_gpa": 8.2,
        "onboarding_completed": True,
    })
    assert p_res.status_code == 200
    assert p_res.json()["user"]["profile"]["university_name"] == custom_uni

    # Custom subject & topic & grading edge cases
    sub = client.post("/api/subjects", json={
        "code": "CUST101",
        "name": "Môn học tự nhập kiểm thử",
        "major_group": "Tự nhập",
        "credits": 3,
        "topics": [{"chapter": "Ch 1", "name": "Chủ đề tùy chỉnh XYZ"}],
    }).json()
    assert sub["topics"][0]["name"] == "Chủ đề tùy chỉnh XYZ"

    # Weight sum != 100% must fail
    bad_w = client.put(f"/api/subjects/{sub['id']}/components", json=[
        {"name": "Giữa kỳ", "component_type": "MIDTERM", "weight": 30, "max_score": 10},
        {"name": "Cuối kỳ", "component_type": "FINAL", "weight": 50, "max_score": 10, "is_final": True},
    ])
    assert bad_w.status_code == 400

    # Enroll with failures=5 (must persist 5, NOT clamp to 3!)
    enr = client.post("/api/enrollments", json={
        "subject_id": sub["id"], "past_failures": 5, "term_name": "HK1 2026-2027"
    }).json()
    assert enr["past_failures"] == 5

    # Score > max_score must fail
    comp_id = enr["components"][0]["id"]
    bad_g = client.put(f"/api/enrollments/{enr['id']}/grades", json=[
        {"component_id": comp_id, "score": 15.0}
    ])
    assert bad_g.status_code == 400

    # Missing scores must NOT become 0
    g_res = client.put(f"/api/enrollments/{enr['id']}/grades", json=[
        {"component_id": comp_id, "score": 8.0},
        {"component_id": enr["components"][1]["id"], "score": None},
    ]).json()
    assert g_res["summary"]["current_average_10"] == 8.0
    assert g_res["summary"]["final_score_actual_10"] is None

    # Assessment validation: failures = 0, 3, 5, 10 succeed; negative fails
    for fval in (0, 3, 5, 10):
        ar = client.post("/api/assessments/analyze", json={
            "subject_name": "Giải tích 1", "topic_name": "Đạo hàm",
            "g1": 6.0, "g2": 5.5, "grade_scale": "SCALE_10",
            "studytime": 2, "failures": fval, "absences": 1, "create_plan": False,
        })
        assert ar.status_code == 200
        assert ar.json()["assessment"]["failures"] == fval
        if fval > 3:
            assert ar.json()["assessment"]["out_of_distribution"] is True

    neg_ar = client.post("/api/assessments/analyze", json={
        "subject_name": "Giải tích 1", "g1": 6.0, "g2": 5.5, "failures": -1,
    })
    assert neg_ar.status_code == 422

    # Infeasible study plan warning
    infeas = client.post("/api/plans", json={
        "title": "Ôn cấp tốc 2 ngày",
        "duration_days": 2,
        "daily_hours": 0.5,
        "days_per_week": 7,
        "topics": ["Chủ đề 1", "Chủ đề 2", "Chủ đề 3", "Chủ đề 4", "Chủ đề 5"],
    }).json()
    assert infeas["is_feasible"] is False
    assert "Cảnh báo" in infeas["feasibility_warning"]

    # Student B cannot edit Student A's enrollment or view A's data
    u2 = f"svb_{secrets.token_hex(3)}"
    client.post("/api/auth/register", json={
        "username": u2, "email": f"{u2}@test.local", "full_name": "Sinh viên B", "password": "Password@123"
    })
    assert client.put(f"/api/enrollments/{enr['id']}", json={"past_failures": 0}).status_code == 404
    assert client.get("/api/admin/overview").status_code == 403
    assert client.get("/api/advisor/students").status_code == 403
    assert client.get("/api/lecturer/classes").status_code == 403


def test_quiz_no_answer_leakage_before_submit(client: TestClient):
    _login(client, "sinhvien")
    q_all = client.get("/api/questions").json()
    assert len(q_all) >= 100
    assert len({q["subject_id"] for q in q_all if q["subject_id"]}) >= 10

    started = client.post("/api/quizzes/start", json={"question_count": 3, "time_limit_minutes": 10}).json()
    assert len(started["questions"]) == 3
    for q in started["questions"]:
        assert "explanation" not in q
        for opt in q["options"]:
            assert "is_correct" not in opt

    answers = {str(q["id"]): q["options"][0]["id"] for q in started["questions"]}
    submitted = client.post(f"/api/quizzes/{started['attempt_id']}/submit", json={"answers": answers}).json()
    assert 0 <= submitted["score"] <= 10
    assert len(submitted["review"]) == 3
    assert "explanation" in submitted["review"][0]


def test_rbac_lecturer_advisor_admin(client: TestClient):
    # Confirm password mismatch rejected
    bad_reg = client.post("/api/auth/register", json={
        "username": f"bad_{secrets.token_hex(3)}",
        "email": f"bad_{secrets.token_hex(3)}@test.local",
        "full_name": "Test Bad",
        "password": "Password@123",
        "confirm_password": "Different@123",
    })
    assert bad_reg.status_code == 400

    # Self-registration ALWAYS creates STUDENT (even if extra role field is passed)
    lec_u = f"lec_{secrets.token_hex(3)}"
    r = client.post("/api/auth/register", json={
        "username": lec_u, "email": f"{lec_u}@test.local",
        "full_name": "GV Moi", "password": "Password@123", "confirm_password": "Password@123",
        "role": "ADMIN",
    })
    assert r.status_code == 200 and r.json()["user"]["role"] == "STUDENT"

    # Demo lecturer owns IT201-DEMO
    assert _login(client, "giangvien").status_code == 200
    classes = client.get("/api/lecturer/classes").json()
    assert len(classes) >= 1
    cls_id = classes[0]["id"]

    # Admin promotes user to LECTURER, then verify isolation on giangvien's class
    assert _login(client, "admin").status_code == 200
    users = client.get("/api/admin/users").json()
    target = next(u for u in users if u["username"] == lec_u)
    assert client.put(f"/api/admin/users/{target['id']}", json={"role": "LECTURER", "status": "ACTIVE"}).status_code == 200

    assert _login(client, lec_u, "Password@123").status_code == 200
    assert client.get(f"/api/lecturer/classes/{cls_id}").status_code == 403

    # SCALE_20 assessment check
    sc20 = client.post("/api/assessments/analyze", json={
        "subject_name": "Giải tích 1", "g1": 12, "g2": 10, "grade_scale": "SCALE_20",
        "studytime": 2, "failures": 0, "absences": 1, "create_plan": False,
    })
    assert sc20.status_code == 200

    # Advisor only sees assigned students
    assert _login(client, "covan").status_code == 200
    assigned = client.get("/api/advisor/students").json()
    assigned_usernames = {s["username"] for s in assigned}
    assert "sinhvien" in assigned_usernames

    # Admin sees ML comparison & metrics
    assert _login(client, "admin").status_code == 200
    models_data = client.get("/api/admin/models").json()
    assert len(models_data["active"]["rows"]) == 4
    assert "study_requests_total" in client.get("/metrics").text


def test_v21_question_bank_full_crud_and_snapshot(client: TestClient):
    assert _login(client, "giangvien").status_code == 200

    # Paginated list + stats from DB
    page1 = client.get("/api/questions?paginated=true&page=1&page_size=10").json()
    assert page1["total"] >= 100
    assert len(page1["items"]) == 10
    assert page1["stats"]["total"] >= 100

    # Duplicate options must be rejected
    bad_q = client.post("/api/questions", json={
        "chapter": "Ch 1", "topic_name": "Kiểm thử", "content": "Câu hỏi trùng đáp án?",
        "difficulty": "EASY", "status": "PUBLISHED",
        "options": [{"content": "A", "is_correct": True}, {"content": "a", "is_correct": False}],
    })
    assert bad_q.status_code == 400

    # Create valid question
    created = client.post("/api/questions", json={
        "chapter": "Chương 9", "topic_name": "Chủ đề Test v2.1",
        "content": "Nội dung câu hỏi ban đầu cho bài kiểm tra snapshot?",
        "explanation": "Giải thích gốc",
        "difficulty": "MEDIUM", "status": "PUBLISHED",
        "options": [
            {"content": "Đáp án đúng gốc", "is_correct": True},
            {"content": "Đáp án sai gốc", "is_correct": False},
        ],
    }).json()
    qid = created["id"]
    assert created["version"] == 1

    # Similar search excludes self
    sim = client.get(f"/api/questions/similar?q=Nội dung câu hỏi ban đầu&exclude_id={qid}").json()
    assert all(item["id"] != qid for item in sim)

    # Duplicate & export & template
    dup = client.post(f"/api/questions/{qid}/duplicate").json()
    assert dup["status"] == "DRAFT"
    assert client.get("/api/questions/export").status_code == 200
    assert client.get("/api/questions/template").status_code == 200

    # Student takes a quiz containing this topic, then lecturer edits question -> snapshot preserves original!
    assert _login(client, "sinhvien").status_code == 200
    started = client.post("/api/quizzes/start", json={"topic_name": "Chủ đề Test v2.1", "question_count": 1}).json()
    ans_id = started["questions"][0]["options"][0]["id"]
    sub = client.post(f"/api/quizzes/{started['attempt_id']}/submit", json={"answers": {str(qid): ans_id}}).json()
    assert sub["total_count"] == 1

    # Lecturer edits question content & version increments
    assert _login(client, "giangvien").status_code == 200
    edited = client.put(f"/api/questions/{qid}", json={
        "chapter": "Chương 9", "topic_name": "Chủ đề Test v2.1",
        "content": "Nội dung câu hỏi ĐÃ ĐƯỢC CHỈNH SỬA?",
        "explanation": "Giải thích mới",
        "difficulty": "HARD", "status": "PUBLISHED",
        "options": [
            {"content": "Đáp án mới 1", "is_correct": False},
            {"content": "Đáp án mới 2", "is_correct": True},
        ],
    }).json()
    assert edited["version"] == 2
    assert edited["content"] == "Nội dung câu hỏi ĐÃ ĐƯỢC CHỈNH SỬA?"

    # Verify student's submitted attempt snapshot still has original question text!
    assert _login(client, "sinhvien").status_code == 200
    att_detail = client.get(f"/api/quizzes/attempts/{started['attempt_id']}").json()
    assert att_detail["answers"][0]["snapshot"]["content"] == "Nội dung câu hỏi ban đầu cho bài kiểm tra snapshot?"

    # Bulk archive & delete cleanup
    assert _login(client, "giangvien").status_code == 200
    bulk = client.post("/api/questions/bulk-action", json={"ids": [dup["id"]], "action": "DELETE"}).json()
    assert bulk["affected"] == 1


def test_v21_explainability_and_what_if_simulator(client: TestClient):
    assert _login(client, "sinhvien").status_code == 200
    before_hist = len(client.get("/api/assessments/history").json())

    # What-If simulation must NOT create new assessment
    sim = client.post("/api/ai/simulate", json={
        "subject_name": "Giải tích 1",
        "baseline": {"g1": 4.0, "g2": 3.5, "grade_scale": "SCALE_10", "studytime": 1, "failures": 1, "absences": 8},
        "simulated": {"g1": 7.5, "g2": 8.0, "grade_scale": "SCALE_10", "studytime": 4, "failures": 0, "absences": 0},
    }).json()
    assert sim["baseline"]["risk_score"] > sim["simulated"]["risk_score"]
    assert sim["delta_risk"] < 0
    assert len(sim["baseline"]["explainability"]["local_contributions"]) == 5
    after_hist = len(client.get("/api/assessments/history").json())
    assert after_hist == before_hist

    # Save & list scenario
    saved = client.post("/api/ai/scenarios", json={
        "name": "Kịch bản kiểm thử",
        "subject_name": "Giải tích 1",
        "baseline": {"g1": 4.0, "g2": 3.5, "grade_scale": "SCALE_10", "studytime": 1, "failures": 1, "absences": 8},
        "simulated": {"g1": 7.5, "g2": 8.0, "grade_scale": "SCALE_10", "studytime": 4, "failures": 0, "absences": 0},
    }).json()
    assert saved["ok"] is True
    assert len(client.get("/api/ai/scenarios").json()) >= 1


def test_v21_lecturer_early_warning_and_advisor_support_plans(client: TestClient):
    assert _login(client, "giangvien").status_code == 200
    an = client.get("/api/lecturer/analytics").json()
    assert an["total_classes"] >= 1
    ew = client.get("/api/lecturer/early-warning?risk_filter=ALL").json()
    assert len(ew) >= 1

    # Advisor creates and updates a persisted SupportPlan
    assert _login(client, "covan").status_code == 200
    assigned = client.get("/api/advisor/students").json()
    sid = assigned[0]["student_id"]
    plan = client.post("/api/advisor/support-plans", json={
        "student_id": sid,
        "title": "Kế hoạch hỗ trợ Giải tích 1",
        "goal": "Đạt >= 6.0 cuối kỳ",
        "action_steps": "Họp cố vấn tuần 1, luyện 20 câu trắc nghiệm",
        "priority": "HIGH",
    }).json()
    assert plan["status"] == "IN_PROGRESS"
    updated = client.put(f"/api/advisor/support-plans/{plan['id']}", json={"status": "MONITORING"}).json()
    assert updated["status"] == "MONITORING"
