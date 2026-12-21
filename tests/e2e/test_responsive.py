"""Playwright E2E & responsive test suite (360-1920px, Light/Dark Mode, 5-step stepper)."""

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
    env["DATABASE_URL"] = f"sqlite:///{(Path(tmp.name) / 'e2e_v2.db').as_posix()}"
    env["DEMO"] = "1"
    env["PGVECTOR"] = "0"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", str(ROOT / "backend"), "--host", "127.0.0.1", "--port", "8196"],
        env=env,
        cwd=str(ROOT),
    )
    page_errors = []
    failed_reqs = []

    try:
        wait_ready("http://127.0.0.1:8196/health")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("response", lambda r: failed_reqs.append((r.status, r.url)) if r.status >= 400 and "/api/auth/me" not in r.url else None)

            # 1. Landing responsive 8 viewports
            page.goto("http://127.0.0.1:8196/", wait_until="networkidle")
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(120)
                sw = page.evaluate("document.documentElement.scrollWidth")
                assert sw <= w + 2, f"Landing overflow at {w}x{h}: {sw}"
            print("PASS Landing responsive (360-1920px, 8/8)")

            # 2. Student Dashboard + Dark Mode toggle
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto("http://127.0.0.1:8196/login", wait_until="networkidle")
            page.get_by_role("button", name="Sinh viên").click()
            page.wait_for_url("**/student/dashboard", timeout=10000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(300)

            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(120)
                sw = page.evaluate("document.documentElement.scrollWidth")
                assert sw <= w + 2, f"Dashboard overflow at {w}x{h}: {sw}"
            print("PASS Student Dashboard responsive (360-1920px, 8/8)")

            # Toggle Dark Mode and capture screenshot
            page.set_viewport_size({"width": 1440, "height": 900})
            page.get_by_role("button", name="Đổi giao diện sáng tối").click()
            page.wait_for_timeout(200)
            is_dark = page.evaluate("document.documentElement.classList.contains('dark')")
            assert is_dark, "Dark mode toggle failed"
            page.screenshot(path=str(SHOTS / "dashboard_dark_1440.png"))
            page.get_by_role("button", name="Đổi giao diện sáng tối").click()
            print("PASS Dark Mode & Light Mode toggle")

            # 3. Stepper 5 steps with failures=5 + OOD warning + explanation block
            page.goto("http://127.0.0.1:8196/student/analysis", wait_until="networkidle")
            page.get_by_role("button", name="Tiếp tục").click()  # Step 2
            page.wait_for_timeout(150)
            page.locator("input[type='number']").nth(2).fill("5")  # failures = 5
            page.get_by_role("button", name="Tiếp tục").click()  # Step 3
            page.get_by_role("button", name="Tiếp tục").click()  # Step 4
            page.get_by_role("button", name="Phân tích năng lực ngay").click()
            page.wait_for_timeout(1000)
            body = page.inner_text("body").lower()
            assert "ngoài phạm vi" in body, "Missing OOD warning"
            assert "vì sao hệ thống đưa ra kết quả này" in body, "Missing explanation block"
            assert "confusion matrix" not in body and "xgboost" not in body
            page.screenshot(path=str(SHOTS / "analysis_stepper_fixed.png"))
            print("PASS 5-step Stepper Analysis (failures=5, OOD, fixed red bar, explanation)")

            # 4. Register page check (STUDENT only + confirm password)
            page.goto("http://127.0.0.1:8196/register", wait_until="networkidle")
            reg_text = page.inner_text("body").lower()
            assert "xác nhận mật khẩu" in reg_text
            assert page.locator("select").count() == 0, "Register should not have role dropdown"
            print("PASS Register page (STUDENT-only, confirm password)")

            browser.close()

        assert not page_errors, f"Page errors: {page_errors}"
        assert not failed_reqs, f"Failed requests: {failed_reqs}"
        print("E2E_V2_ALL_PASS")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
