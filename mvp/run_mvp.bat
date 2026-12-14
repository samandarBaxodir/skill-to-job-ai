@echo off
cd /d "%~dp0"
echo Starting Skill to Job — Python Developer MVP Server on http://127.0.0.1:8000 ...
start http://127.0.0.1:8000
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
