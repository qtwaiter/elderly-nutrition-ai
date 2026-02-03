@echo off
cd /d "e:\Downloads\AIworking\elderly_care_nutrition\elderly-nutrition-ai\backend"
"e:\Downloads\AIworking\elderly_care_nutrition\elderly-nutrition-ai\backend\venv311\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
