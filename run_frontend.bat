@echo off
echo =======================================
echo   AI Moderation Dashboard (Frontend)
echo =======================================
echo.

echo Starting Streamlit dashboard...
echo Dashboard will open at: http://localhost:8501
echo Backend should be running at: http://localhost:8000
echo.

streamlit run frontend/dashboard.py --server.port 8501
