# Docker 部署指南 - AI养老食堂菜谱营养风险评估系统

## 📋 项目结构

```
elderly-nutrition-ai/
├── Dockerfile                    # Docker 构建文件
├── docker-compose.yml            # Docker Compose 配置
├── build-docker.bat             # Windows 构建脚本
├── .dockerignore                # Docker 忽略文件
├── docker/                      # Docker 配置文件目录
│   ├── nginx.conf              # Nginx 配置
│   ├── supervisord.conf        # 进程管理配置
│   ├── start.sh                # 容器启动脚本
│   └── README.md               # 详细部署说明
├── backend/                     # 后端代码
├── frontend/                    # 前端代码
└── DOCKER_DEPLOY.md            # 本文件
```

## 🚀 快速开始

### 方式一：Windows 构建 + 群晖部署（推荐）

#### 步骤 1：在 Windows 上构建镜像

```batch
# 双击运行
build-docker.bat
```

或手动执行：

```batch
# 构建镜像
docker build -t elderly-nutrition-ai:latest .

# 保存镜像
docker save elderly-nutrition-ai:latest -o dist\elderly-nutrition-ai.tar
```

#### 步骤 2：传输到群晖

将 `dist/elderly-nutrition-ai.tar` 文件复制到群晖 NAS。

#### 步骤 3：在群晖上加载镜像

通过 SSH 连接到群晖：

```bash
# 加载镜像
docker load -i /volume1/docker/elderly-nutrition-ai.tar

# 验证镜像
docker images | grep elderly-nutrition-ai
```

#### 步骤 4：运行容器

```bash
docker run -d \
  --name elderly-nutrition-ai \
  -p 8080:80 \
  -v /volume1/docker/elderly-nutrition-ai/data:/app/data \
  -v /volume1/docker/elderly-nutrition-ai/logs:/app/logs \
  --restart unless-stopped \
  elderly-nutrition-ai:latest
```

### 方式二：群晖直接构建（需要群晖 Container Manager）

#### 步骤 1：复制项目文件
将以下文件复制到群晖的某个文件夹（如 `/volume1/docker/elderly-nutrition-ai/`）：
- `Dockerfile`
- `docker-compose.yml`
- `docker/` 目录（包含 nginx.conf、supervisord.conf、start.sh）

#### 步骤 2：使用 Container Manager 部署

1. 打开 DSM → Container Manager
2. 点击「项目」→「新建」
3. 选择项目文件夹
4. 选择「使用现有的 docker-compose.yml」
5. 点击「下一步」→「完成」

或命令行方式：

```bash
cd /volume1/docker/elderly-nutrition-ai
docker-compose up -d --build
```

## 🌐 访问应用

- **Web 界面**: `http://群晖IP:8080`
- **API 文档**: `http://群晖IP:8080/docs`
- **健康检查**: `http://群晖IP:8080/api/health`

## ⚙️ 配置说明

### 端口映射
| 容器端口 | 默认主机端口 | 说明 |
|---------|-------------|------|
| 80 | 8080 | Web 访问端口 |

如需修改端口，编辑 `docker-compose.yml`：
```yaml
ports:
  - "3000:80"  # 改为 3000 端口
```

### 数据持久化
以下目录会被持久化保存：

| 容器内路径 | 建议映射路径 | 说明 |
|-----------|-------------|------|
| `/app/data` | `./data` | 数据目录（上传文件、报告、数据库） |
| `/app/logs` | `./logs` | 日志目录 |

### 环境变量

| 变量名 | 说明 | 默认值 |
|-------|------|--------|
| `DEBUG` | 调试模式 | `false` |
| `DEFAULT_LLM_PROVIDER` | 默认LLM提供商 | `deepseek` |
| `DEFAULT_LLM_API_KEY` | API密钥（可选） | 无 |
| `DEFAULT_LLM_MODEL` | 默认模型 | `deepseek-chat` |

## 🔧 常用命令

### 查看日志
```bash
# 查看所有日志
docker-compose logs

# 实时查看后端日志
docker-compose logs -f backend

# 查看 Nginx 日志
docker-compose logs nginx
```

### 管理容器
```bash
# 停止容器
docker-compose down

# 重启容器
docker-compose restart

# 进入容器
docker exec -it elderly-nutrition-ai /bin/bash

# 查看容器状态
docker ps | grep elderly-nutrition-ai
```

### 备份数据
```bash
# 备份数据目录
tar -czvf backup-$(date +%Y%m%d).tar.gz ./data
```

## 📊 系统要求

- **CPU**: X86_64 架构（群晖 S920 J4125 支持 ✓）
- **内存**: 建议 2GB+
- **存储**: 建议 5GB+
- **网络**: 需要互联网连接（调用大模型 API）

## 🐛 故障排查

### 容器无法启动
```bash
# 查看详细日志
docker logs elderly-nutrition-ai

# 检查端口占用
netstat -tlnp | grep 8080
```

### API 无法访问
```bash
# 进入容器检查
docker exec -it elderly-nutrition-ai /bin/bash

curl http://localhost/api/health
```

### 数据丢失
确保正确映射了数据卷：
```bash
# 检查卷映射
docker inspect elderly-nutrition-ai | grep -A 10 "Mounts"
```

## 📝 注意事项

1. **首次启动**需要 1-2 分钟初始化
2. **API 密钥**可在 Web 界面的「模型设置」中配置
3. **数据备份**定期备份 `./data` 目录
4. **端口冲突**如果 8080 被占用，请修改映射端口

## 📞 支持

如有问题，请检查：
1. `docker/README.md` 详细说明
2. 容器日志：`docker logs elderly-nutrition-ai`
3. 项目 README.md
