@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo [StudyPath AI] Dung cac container Docker...
docker compose --profile full down
pause
