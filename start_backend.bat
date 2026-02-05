@echo off
cd /d "%~dp0backend"
echo 正在启动后端服务...
echo 请访问 http://localhost:8000
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
