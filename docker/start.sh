#!/bin/sh
# AI养老食堂菜谱营养风险评估系�?- Docker启动脚本

set -e

echo "=========================================="
echo "  AI养老食堂菜谱营养风险评估系�?
echo "  版本: 1.0.0"
echo "=========================================="

# 创建必要的目�?
echo "[1/4] 创建数据目录..."
mkdir -p /app/data/uploads /app/data/outputs /app/data/db /app/logs

# 设置权限
echo "[2/4] 设置目录权限..."
chmod -R 755 /app/data
chmod -R 755 /app/logs

# 复制初始数据（如果不存在�?
echo "[3/4] 检查初始数�?.."
if [ ! -f "/app/data/ingredients.json" ] && [ -f "/app/backend/data/ingredients.json" ]; then
    echo "  - 复制食材库数�?
    cp /app/backend/data/ingredients.json /app/data/
fi

if [ ! -f "/app/data/health_data.json" ] && [ -f "/app/backend/data/health_data.json" ]; then
    echo "  - 复制健康数据"
    cp /app/backend/data/health_data.json /app/data/
fi

if [ ! -f "/app/data/dishes.json" ] && [ -f "/app/backend/data/dishes.json" ]; then
    echo "  - 复制菜品库数�?
    cp /app/backend/data/dishes.json /app/data/
fi

# 测试Nginx配置
echo "[4/4] 检查Nginx配置..."
nginx -t

echo ""
echo "=========================================="
echo "  启动服务..."
echo "=========================================="
echo "  - 前端访问: http://<your-ip>:80"
echo "  - API访问: http://<your-ip>:80/api/"
echo "  - 数据目录: /app/data"
echo "=========================================="
echo ""

# 启动supervisord
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf