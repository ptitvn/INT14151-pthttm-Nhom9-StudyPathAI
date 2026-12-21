@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo [StudyPath AI] Chay kiem thu Backend & ML (Pytest)...
".venv\Scripts\pytest.exe" backend\tests\test_api.py -v || goto fail
echo [StudyPath AI] Chay kiem thu E2E & Responsive (Playwright)...
".venv\Scripts\python.exe" tests\e2e\test_responsive.py || goto fail
echo Tat ca kiem thu PASS!
pause
exit /b
:fail
echo [LOI] Mot so kiem thu khong dat. Xem chi tiet o tren.
pause
exit /b 1
