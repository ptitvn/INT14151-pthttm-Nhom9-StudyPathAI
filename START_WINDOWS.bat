@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
if not exist ".venv\ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
  echo OK > ".venv\ready"
)
echo StudyPath AI - http://127.0.0.1:8000 - Ctrl+C to stop
".venv\Scripts\python.exe" start.py || goto fail
exit /b
:fail
echo Check Python 3.12 x64, Internet and port 8000. See README.md.
pause
exit /b 1
