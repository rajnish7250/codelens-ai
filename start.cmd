@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.13 -V >nul 2>&1 && (py -3.13 -m venv .venv) || py -3.12 -m venv .venv || goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt || goto fail
.venv\Scripts\python.exe -m pytest -q || goto fail
echo Open http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn backend.main:app --no-access-log
:fail
pause
