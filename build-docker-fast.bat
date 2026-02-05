@echo off
echo ==========================================
echo   AI养老食堂菜谱营养风险评估系统
echo   Docker镜像构建脚本 - 快速版(内嵌脚本)
echo ==========================================
echo.

docker --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker未安装或未启动，请先安装Docker Desktop
    pause
    exit /b 1
)

echo [1/3] 正在构建Docker镜像（使用内嵌启动脚本）...
docker build -f Dockerfile.fast -t elderly-nutrition-ai:latest .

if errorlevel 1 (
    echo [错误] 镜像构建失败
    pause
    exit /b 1
)

echo.
echo [2/3] 保存镜像到文件...
if not exist "dist" mkdir dist
docker save elderly-nutrition-ai:latest -o dist\elderly-nutrition-ai.tar

if errorlevel 1 (
    echo [错误] 镜像保存失败
    pause
    exit /b 1
)

echo.
echo [3/3] 压缩镜像文件...
if exist "dist\elderly-nutrition-ai.zip" del "dist\elderly-nutrition-ai.zip"
powershell -Command "Compress-Archive -Path 'dist\elderly-nutrition-ai.tar' -DestinationPath 'dist\elderly-nutrition-ai.zip' -Force"

echo.
echo ==========================================
echo   构建完成！
echo ==========================================
docker images elderly-nutrition-ai:latest --format "镜像大小: {{.Size}}"
echo   镜像文件: dist\elderly-nutrition-ai.tar
echo   压缩文件: dist\elderly-nutrition-ai.zip
echo.
echo   本地测试命令:
echo   docker run -d --name elderly-nutrition-ai -p 8080:80 elderly-nutrition-ai:latest
echo   然后访问: http://localhost:8080
echo ==========================================
pause
