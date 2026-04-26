@echo off
title InstituteMail — Backend Setup & Launch
color 0A
echo.
echo  =========================================
echo   InstituteMail Mediation System
echo   Backend Setup Script
echo  =========================================
echo.

cd /d "%~dp0backend"

echo [1/4] Installing Python dependencies...
pip install fastapi uvicorn sqlalchemy alembic python-jose passlib pydantic python-dotenv google-generativeai google-auth google-api-python-client google-auth-oauthlib bcrypt python-multipart

echo.
echo [2/4] Setting up database and seeding initial data...
python seed_data.py

echo.
echo [3/4] Starting FastAPI backend server...
echo       → API:  http://localhost:8000
echo       → Docs: http://localhost:8000/docs
echo.
echo [4/4] When server is running, open a new browser tab at:
echo       dashboard\index.html  (or serve with: python -m http.server 3000 from dashboard folder)
echo.
echo  Login: mediator@institution.edu / mediator123
echo.

start "" "http://localhost:8000/docs"
uvicorn main:app --reload --host 0.0.0.0 --port 8000

pause
