# Docker 部署指南

## 群晖 S920 (X86) Docker 部署说明

### 方法一：使用 Docker Compose（推荐）

#### 1. 准备文件
将以下文件复制到群晖 NAS 的某个文件夹（如 `/docker/elderly-nutrition-ai/`）：
- `docker-compose.yml`
- `Dockerfile`
- `docker/` 目录

#### 2. 构建并启动
通过 SSH 连接到群晖，进入项目目录：

```bash
cd /volume1/docker/elderly-nutrition-ai
docker-compose up -d --build
```

#### 3. 访问应用
打开浏览器访问：`http://群晖IP:8080`

---

### 方法二：导入预构建镜像

#### 1. 在 Windows 上构建镜像
在 Windows 电脑上运行：

```batch
build-docker.bat
```

#### 2. 传输到群晖
将生成的 `dist/elderly-nutrition-ai.tar` 文件传输到群晖 NAS。

#### 3. 在群晖上导入镜像
通过 SSH 连接到群晖：

```bash
# 导入镜像
docker load -i /path/to/elderly-nutrition-ai.tar

# 查看镜像
docker images | grep elderly-nutrition-ai
```

#### 4. 使用群晖 Docker 套件运行

1. 打开群晖 DSM → 套件中心 → Docker
2. 在「映像」标签中，应该能看到 `elderly-nutrition-ai` 镜像
3. 点击「启动」创建容器
4. 配置如下：
   - 容器名称：`elderly-nutrition-ai`
   - 端口映射：`8080` → `80`（容器）
   - 卷映射：
     - `/volume1/docker/elderly-nutrition-ai/data` → `/app/data`
     - `/volume1/docker/elderly-nutrition-ai/logs` → `/app/logs`
   - 环境变量（可选）：
     - `DEBUG=false`
     - `DEFAULT_LLM_PROVIDER=deepseek`
     - `DEFAULT_LLM_API_KEY=你的API密钥`
5. 点击「应用」启动容器

---

### 方法三：使用群晖 Container Manager (DSM 7.2+)

#### 1. 构建或导入镜像
参考方法二导入镜像

#### 2. 使用 Container Manager
1. 打开 Container Manager 套件
2. 点击「项目」→「新建」
3. 选择包含 `docker-compose.yml` 的文件夹
4. 选择「使用现有的 docker-compose.yml」
5. 点击「下一步」完成部署

---

## 配置说明

### 端口配置
- 容器内部使用端口 `80`
- 外部访问端口默认为 `8080`（可在 docker-compose.yml 中修改）

### 数据持久化
以下数据会被持久化保存：
- `/app/data/uploads` - 上传的文件
- `/app/data/outputs` - 生成的报告
- `/app/data/db` - 数据库文件
- `/app/data/*.json` - 食材库、健康数据、菜品库

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DEBUG` | 调试模式 | `false` |
| `DEFAULT_LLM_PROVIDER` | 默认LLM提供商 | `deepseek` |
| `DEFAULT_LLM_API_KEY` | 默认API密钥 | 无 |
| `DEFAULT_LLM_MODEL` | 默认模型 | `deepseek-chat` |
| `DATA_DIR` | 数据目录 | `/app/data` |

---

## 常见问题

### Q: 镜像构建失败？
A: 确保 Docker Desktop 已安装并运行，且至少有 4GB 可用内存。

### Q: 如何修改端口？
A: 编辑 `docker-compose.yml` 中的 `ports` 部分，例如 `"3000:80"` 表示使用 3000 端口访问。

### Q: 如何备份数据？
A: 备份映射的 `./data` 目录即可。

### Q: 如何更新应用？
A: 
```bash
docker-compose down
docker-compose pull  # 如果使用远程镜像
docker-compose up -d --build
```

### Q: 如何查看日志？
A: 
```bash
# 查看所有日志
docker-compose logs

# 查看后端日志
docker-compose logs -f backend

# 进入容器查看详细日志
docker exec -it elderly-nutrition-ai tail -f /app/logs/backend.log
```

---

## 系统要求

- **CPU**: X86_64 架构（群晖 S920 支持）
- **内存**: 建议 2GB 以上
- **存储**: 建议 5GB 以上可用空间
- **网络**: 需要访问互联网以调用大模型 API
