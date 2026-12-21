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
