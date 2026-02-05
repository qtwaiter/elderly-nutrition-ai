@echo off
echo ==========================================
echo   AI养老食堂菜谱营养风险评估系统
echo   Docker镜像构建脚本 - 精简版
echo ==========================================
echo.

docker --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker未安装或未启动
    pause
    exit /b 1
)

echo [1/3] 正在构建精简版Docker镜像...
docker build -f Dockerfile.mini -t elderly-nutrition-ai:mini .

if errorlevel 1 (
    echo [错误] 镜像构建失败
    pause
    exit /b 1
)

echo.
echo [2/3] 保存镜像到文件...
if not exist "dist" mkdir dist
docker save elderly-nutrition-ai:mini -o dist\elderly-nutrition-ai-mini.tar

if errorlevel 1 (
    echo [错误] 镜像保存失败
    pause
    exit /b 1
)

echo.
echo [3/3] 压缩镜像文件...
if exist "dist\elderly-nutrition-ai-mini.zip" del "dist\elderly-nutrition-ai-mini.zip"
powershell -Command "Compress-Archive -Path 'dist\elderly-nutrition-ai-mini.tar' -DestinationPath 'dist\elderly-nutrition-ai-mini.zip' -Force"

echo.
echo ==========================================
echo   构建完成！
echo ==========================================
docker images elderly-nutrition-ai:mini --format "镜像大小: {{.Size}}"
echo   镜像文件: dist\elderly-nutrition-ai-mini.tar
echo   压缩文件: dist\elderly-nutrition-ai-mini.zip
echo ==========================================
pause
