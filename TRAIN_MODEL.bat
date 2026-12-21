@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo [StudyPath AI] Huan luyen lai 4 mo hinh ML va xuat bao cao + 8 bieu do...
set LOG_MLFLOW=1
".venv\Scripts\python.exe" machine-learning\training\train_all.py || goto fail
echo Hoan tat! Xem ket qua tai machine-learning\reports\evaluation_report.md
pause
exit /b
:fail
echo [LOI] Huan luyen that bai. Kiem tra moi truong .venv.
pause
exit /b 1
