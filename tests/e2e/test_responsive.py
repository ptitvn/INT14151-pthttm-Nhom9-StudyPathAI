"""Playwright E2E & 8-viewport responsive test suite."""

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
VIEWPORTS = [
    (1920, 1080),
    (1536, 864),
    (1440, 900),
    (1366, 768),
    (1024, 768),
    (768, 1024),
    (390, 844),
    (375, 812),
]

SHOTS = ROOT / "tests" / "e2e" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)


def wait_ready(url: str, timeout: float = 40.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Server did not become ready at {url}")


def main():
    tmp = tempfile.TemporaryDirectory()
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{(Path(tmp.name) / 'e2e.db').as_posix()}"
    env["DEMO"] = "1"
    env["PGVECTOR"] = "0"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", str(ROOT / "backend"), "--host", "127.0.0.1", "--port", "8195"],
        env=env,
        cwd=str(ROOT),
    )
    console_errors = []
    page_errors = []
    failed_reqs = []

    try:
        wait_ready("http://127.0.0.1:8195/health")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: failed_reqs.append((r.status, r.url)) if r.status >= 400 and "/api/auth/me" not in r.url else None)

            # 1. Landing Page responsive check
            page.goto("http://127.0.0.1:8195/", wait_until="networkidle")
            page.screenshot(path=str(SHOTS / "landing_1440.png"), full_page=False)
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(150)
                sw = page.evaluate("document.documentElement.scrollWidth")
                assert sw <= w + 2, f"Landing overflow at {w}x{h}: scrollWidth={sw}"
            print("PASS Landing responsive (8/8 viewports)")

            # 2. Login as Student
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto("http://127.0.0.1:8195/login", wait_until="networkidle")
            page.screenshot(path=str(SHOTS / "login_1440.png"))
            page.get_by_role("button", name="Sinh viên").click()
            page.wait_for_url("**/student/dashboard", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOTS / "student_dashboard_1440.png"))

            # Responsive check on Student Dashboard
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(150)
                sw = page.evaluate("document.documentElement.scrollWidth")
                assert sw <= w + 2, f"Dashboard overflow at {w}x{h}: scrollWidth={sw}"
            print("PASS Student Dashboard responsive (8/8 viewports)")

            # 3. Verify Student Analysis supports failures=5 + OOD warning + NO ML internals
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto("http://127.0.0.1:8195/student/analysis", wait_until="networkidle")
            num_inputs = page.locator("input[type='number']")
            num_inputs.nth(2).fill("5")  # failures field
            page.get_by_role("button", name="Phân tích năng lực ngay").click()
            page.wait_for_timeout(1000)
            body_text = page.inner_text("body")
            assert "ngoài phạm vi" in body_text.lower(), "Missing OOD warning for failures=5"
            assert "confusion matrix" not in body_text.lower()
            assert "xgboost" not in body_text.lower()
            page.screenshot(path=str(SHOTS / "student_analysis_ood.png"))
            print("PASS Student Analysis (failures=5, OOD warning, no ML internals)")

            # 4. Student Subjects, Plans, Schedule, Quizzes
            for path in ("/student/subjects", "/student/plans", "/student/schedule", "/student/quizzes"):
                page.goto(f"http://127.0.0.1:8195{path}", wait_until="networkidle")
                page.wait_for_timeout(250)
            print("PASS Student core routes")

            # 5. Admin Login & ML Model Comparison Page
            page.goto("http://127.0.0.1:8195/login", wait_until="networkidle")
            page.get_by_role("button", name="Quản trị").click()
            page.wait_for_url("**/admin", timeout=10000)
            page.goto("http://127.0.0.1:8195/admin/models", wait_until="networkidle")
            page.wait_for_timeout(500)
            admin_text = page.inner_text("body")
            for algo in ("Logistic Regression", "Decision Tree", "XGBoost", "K-Means + Logistic"):
                assert algo in admin_text, f"Missing {algo} on Admin Models page"
            page.screenshot(path=str(SHOTS / "admin_models_1440.png"))
            print("PASS Admin ML Model Comparison page")

            browser.close()

        assert not page_errors, f"Page errors: {page_errors}"
        assert not failed_reqs, f"Failed requests: {failed_reqs}"
        print("Console errors count:", len(console_errors))
        if console_errors:
            print("Console errors:", console_errors[:5])
        print("E2E_ALL_PASS")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
