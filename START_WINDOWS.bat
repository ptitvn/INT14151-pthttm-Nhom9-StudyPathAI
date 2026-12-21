@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [StudyPath AI] Tao moi truong ao Python 3.12...
  py -3.12 -m venv .venv || python -m venv .venv || uv venv --python 3.12 .venv || goto fail
)

if not exist ".venv\ready_v2" (
  echo [StudyPath AI] Cai dat thu vien Backend va Machine Learning...
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt || goto fail
  echo OK > ".venv\ready_v2"
)

if not exist "frontend\dist\index.html" (
  echo [StudyPath AI] Build giao dien React...
  pushd frontend
  call npm install --no-audit --no-fund && call npm run build || (popd & goto fail)
  popd
)

if not exist "machine-learning\models\registry\current" (
  echo [StudyPath AI] Huan luyen 4 mo hinh ML lan dau...
  ".venv\Scripts\python.exe" machine-learning\training\train_all.py || goto fail
)

echo.
echo StudyPath AI dang chay tai http://127.0.0.1:8000 - Nhan Ctrl+C de dung.
".venv\Scripts\python.exe" start.py || goto fail
exit /b

:fail
echo [LOI] Kiem tra Python 3.12 x64, Node.js 22 (neu chua co frontend\dist), Internet va cong 8000.
echo Xem chi tiet trong docs\21_INSTALL_WINDOWS.md.
pause
exit /b 1
