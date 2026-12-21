import os
import subprocess, time, sys, urllib.request
from playwright.sync_api import sync_playwright

proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--port", "8190"])
try:
    for i in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8190/health")
            break
        except:
            time.sleep(0.4)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **(
                {"executable_path": os.environ["CHROME"]}
                if "CHROME" in os.environ
                else {}
            ),
        )
        p = browser.new_page(viewport={"width": 1300, "height": 830})
        p.on("pageerror", lambda e: print("ERROR", e))
        p.set_default_timeout(8000)
        p.goto("http://127.0.0.1:8190")

        def click(label):
            p.get_by_role("button", name=label, exact=True).first.click()

        p.wait_for_timeout(400)
        p.screenshot(path="login.png")
        click("Sinh viên")
        p.wait_for_timeout(500)
        p.screenshot(path="student.png")
        p.locator(".quiz button").first.click()
        p.wait_for_selector(".quiz p:nth-of-type(2)")
        click("Đánh giá mới")
        click("Thử hồ sơ cần hỗ trợ")
        click("Phân tích & lập lộ trình")
        p.locator("input[type=checkbox]").first.click()
        p.wait_for_selector("input:checked")
        click("Lịch sử")
        click("Mô hình AI")
        click("XGBoost")
        p.set_viewport_size({"width": 390, "height": 844})
        assert p.evaluate("document.body.scrollWidth") <= 390
        click("Đăng xuất")
        click("Cố vấn")
        click("Cần hỗ trợ")
        p.locator(".record").first.click()
        p.locator("textarea").first.fill("Ôn tập")
        click("Lưu tư vấn")
        click("Đăng xuất")
        click("Quản trị")
        click("Hệ thống")
        p.get_by_text("Tài khoản (", exact=False).first.wait_for()
        print("BROWSER PASS")
        browser.close()
finally:
    proc.terminate()
    proc.wait()
