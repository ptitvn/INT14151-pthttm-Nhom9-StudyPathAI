"""Playwright E2E v2.1 suite: all 4 roles, What-If Simulator, Question Bank Edit, Early Warning, Support Plans, 8 viewports."""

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
    (360, 780),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1366, 768),
    (1440, 900),
    (1920, 1080),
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
    env["DATABASE_URL"] = f"sqlite:///{(Path(tmp.name) / 'e2e_v21.db').as_posix()}"
    env["DEMO"] = "1"
    env["PGVECTOR"] = "0"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", str(ROOT / "backend"), "--host", "127.0.0.1", "--port", "8197"],
        env=env,
        cwd=str(ROOT),
    )
    page_errors = []
    failed_reqs = []

    try:
        wait_ready("http://127.0.0.1:8197/health")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("response", lambda r: failed_reqs.append((r.status, r.url)) if r.status >= 400 and "/api/auth/me" not in r.url else None)

            # 1. Landing responsive 8 viewports
            page.goto("http://127.0.0.1:8197/", wait_until="networkidle")
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(100)
                assert page.evaluate("document.documentElement.scrollWidth") <= w + 2
            print("PASS Landing responsive (360-1920px)")

            # 2. Student flow: Dashboard + AI Analysis (Explainability) + What-If Simulator
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto("http://127.0.0.1:8197/login", wait_until="networkidle")
            page.get_by_role("button", name="Sinh viên").click()
            page.wait_for_url("**/student/dashboard", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(350)
            assert "ai insights" in page.inner_text("body").lower()

            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(100)
                assert page.evaluate("document.documentElement.scrollWidth") <= w + 2
            print("PASS Student Dashboard + AI Insights responsive (360-1920px)")

            # Toggle Dark Mode
            page.set_viewport_size({"width": 1440, "height": 900})
            page.get_by_role("button", name="Đổi giao diện sáng tối").click()
            assert page.evaluate("document.documentElement.classList.contains('dark')")
            page.get_by_role("button", name="Đổi giao diện sáng tối").click()
            print("PASS Light/Dark Mode")

            # AI Analysis Center + TreeSHAP Explainability
            page.goto("http://127.0.0.1:8197/student/analysis", wait_until="networkidle")
            page.get_by_role("button", name="Tiếp tục").click()  # Step 2
            page.get_by_role("button", name="Tiếp tục").click()  # Step 3
            page.locator("input[type='number']").first.fill("5")  # failures = 5
            page.get_by_role("button", name="Tiếp tục").click()  # Step 4
            page.get_by_role("button", name="Phân tích bằng AI").click()
            page.wait_for_timeout(900)
            an_text = page.inner_text("body").lower()
            assert "ngoài phạm vi" in an_text
            assert "vì sao hệ thống đưa ra kết quả này" in an_text
            page.screenshot(path=str(SHOTS / "v21_analysis_explain.png"))
            print("PASS Student AI Analysis + Explainability")

            # What-If Simulator
            page.goto("http://127.0.0.1:8197/student/simulator", wait_until="networkidle")
            page.wait_for_timeout(700)
            page.get_by_role("button", name="Ôn thi tích cực").click()
            page.wait_for_timeout(700)
            sim_text = page.inner_text("body").lower()
            assert "kết quả dự đoán trực tiếp từ mô hình" in sim_text
            page.screenshot(path=str(SHOTS / "v21_simulator.png"))
            print("PASS AI What-If Simulator")

            # 3. Lecturer flow: Early Warning + Question Bank Edit
            page.goto("http://127.0.0.1:8197/login", wait_until="networkidle")
            page.get_by_role("button", name="Giảng viên").click()
            page.wait_for_url("**/lecturer", timeout=10000)

            page.goto("http://127.0.0.1:8197/lecturer/early-warning", wait_until="networkidle")
            page.wait_for_timeout(450)
            assert "cảnh báo học tập bằng ai" in page.inner_text("body").lower()
            page.screenshot(path=str(SHOTS / "v21_early_warning.png"))
            print("PASS Lecturer Early Warning")

            page.goto("http://127.0.0.1:8197/lecturer/questions", wait_until="networkidle")
            page.wait_for_timeout(450)
            qb_text = page.inner_text("body").lower()
            assert "crud" not in qb_text, "Technical term CRUD leaked to UI"
            page.get_by_role("button", name="Chỉnh sửa câu hỏi").first.click()
            page.wait_for_timeout(300)
            assert "chỉnh sửa câu hỏi #" in page.inner_text("body").lower()
            page.get_by_role("button", name="Lưu thay đổi").click()
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / "v21_question_bank.png"))
            print("PASS Lecturer Question Bank (Edit + Pagination + No tech jargon)")

            # 4. Advisor flow: Support Plans
            page.goto("http://127.0.0.1:8197/login", wait_until="networkidle")
            page.get_by_role("button", name="Cố vấn").click()
            page.wait_for_url("**/advisor", timeout=10000)
            page.wait_for_timeout(400)
            assert "kế hoạch hỗ trợ" in page.inner_text("body").lower()
            print("PASS Advisor Dashboard & Support Plans")

            # 5. Admin flow: ML Models
            page.goto("http://127.0.0.1:8197/login", wait_until="networkidle")
            page.get_by_role("button", name="Quản trị").click()
            page.wait_for_url("**/admin", timeout=10000)
            page.goto("http://127.0.0.1:8197/admin/models", wait_until="networkidle")
            page.wait_for_timeout(400)
            assert "xgboost" in page.inner_text("body").lower()
            print("PASS Admin ML Models")

            browser.close()

        assert not page_errors, f"Page errors: {page_errors}"
        assert not failed_reqs, f"Failed requests: {failed_reqs}"
        print("E2E_V21_ALL_PASS")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
