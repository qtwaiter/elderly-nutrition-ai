# AI养老食堂菜谱营养风险评估系统 - Docker镜像
# 适用于群晖S920等X86架构设备

# =================== 阶段1: 构建前端 ===================
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend

# 复制前端依赖文件
COPY frontend/package*.json ./

# 安装依赖
RUN npm install

# 复制前端源代码
COPY frontend/ ./

# 构建前端
RUN npm run build

# =================== 阶段2: Python后端基础镜像 ===================
FROM python:3.11-slim-bookworm AS backend

# 设置工作目录
WORKDIR /app

# 安装系统依赖
# 安装必要的系统库和工具
RUN apt-get update && apt-get install -y --no-install-recommends \
    # 编译依赖
    gcc \
    g++ \
    libc6-dev \
    libffi-dev \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev \
    # WeasyPrint依赖 - PDF生成
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libglib2.0-0 \
    libgtk-3-0 \
    libssl-dev \
    # 其他工具
    curl \
    supervisor \
    nginx \
    # 清理缓存
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 复制Python依赖文件
COPY backend/requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn

# 复制后端代码
COPY backend/ ./backend/

# 创建数据目录
RUN mkdir -p /app/data/uploads /app/data/outputs /app/data/db /app/logs

# =================== 阶段3: 最终镜像 ===================
FROM backend AS final

# 复制前端构建产物
COPY --from=frontend-builder /app/frontend/dist /usr/share/nginx/html

# 复制Nginx配置
COPY docker/nginx.conf /etc/nginx/sites-available/default
RUN rm -f /etc/nginx/sites-enabled/default && \
    ln -s /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default

# 复制Supervisor配置
COPY docker/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# 复制启动脚本
COPY docker/start.sh /start.sh
RUN chmod +x /start.sh

# 设置环境变量
ENV PYTHONPATH=/app/backend \
    DATA_DIR=/app/data \
    UPLOAD_DIR=/app/data/uploads \
    OUTPUT_DIR=/app/data/outputs \
    DATABASE_URL=sqlite:////app/data/db/app.db \
    HOST=0.0.0.0 \
    PORT=8000 \
    DEBUG=false

# 暴露端口
EXPOSE 80

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost/api/health || exit 1

# 使用supervisord启动所有服务
CMD ["/start.sh"]
