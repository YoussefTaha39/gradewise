@echo off
rem Deletes the old exams and adds the five test exams about AI. Lists them and asks first.
cd /d "%~dp0"
set OPENBLAS_NUM_THREADS=1
".venv\Scripts\python.exe" -m flask --app app init-db
".venv\Scripts\python.exe" -m flask --app app add-ai-exams --clean
echo.
pause
