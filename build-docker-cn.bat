@echo off
chcp 65001 >nul 2>&1
echo ==========================================
echo   AI养老食堂菜谱营养风险评估系统
echo   Docker镜像构建脚本 - 国内镜像源版
echo ==========================================
echo.

REM 检查 Docker 是否安装
docker --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker未安装或未启动，请先安装Docker Desktop
    pause
    exit /b 1
)

echo [1/3] 正在构建Docker镜像（使用国内镜像源）...
docker build -f Dockerfile.cn -t elderly-nutrition-ai:latest .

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
echo   镜像文件: dist\elderly-nutrition-ai.tar
echo   压缩文件: dist\elderly-nutrition-ai.zip
echo.
echo   使用方法:
echo   1. 将镜像文件传输到群晖NAS
echo   2. 在群晖Docker中导入镜像
echo   3. 或使用docker-compose部署
echo ==========================================
pause
