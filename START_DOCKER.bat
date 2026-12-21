@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo [StudyPath AI] Khoi dong Full System (PostgreSQL + pgvector + Backend + Frontend)...
docker compose up -d --build || goto fail
echo Da khoi dong! Frontend: http://127.0.0.1:5173 | API Docs: http://127.0.0.1:8000/docs
pause
exit /b
:fail
echo [LOI] Kiem tra Docker Desktop da bat (Linux containers).
pause
exit /b 1
