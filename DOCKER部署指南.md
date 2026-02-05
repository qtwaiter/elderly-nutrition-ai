# AI养老食堂菜谱营养风险评估系统 - Docker 部署指南

本文档详细介绍如何在本地构建 Docker 镜像，并部署到群晖 NAS 使用。

---

## 📋 目录

1. [环境准备](#环境准备)
2. [本地构建](#本地构建)
3. [导出镜像](#导出镜像)
4. [群晖部署](#群晖部署)
5. [日常使用](#日常使用)
6. [故障排除](#故障排除)

---

## 环境准备

### 本地构建环境（Windows）

| 要求 | 说明 |
|-----|------|
| 操作系统 | Windows 10/11 |
| Docker | Docker Desktop 4.0+ |
| 内存 | 建议 8GB+ |
| 磁盘空间 | 至少 10GB 可用空间 |
| 网络 | 需要连接互联网下载基础镜像 |

### 群晖 NAS 要求

| 要求 | 说明 |
|-----|------|
| 型号 | DS920+ 或其他 X86 架构群晖 |
| 系统 | DSM 7.0+ |
| 内存 | 建议 4GB+ |
| 套件 | Container Manager (Docker) |
| 存储空间 | 至少 5GB 可用空间 |

---

## 本地构建

### 步骤 1：准备项目文件

确保项目目录包含以下文件：

```
elderly-nutrition-ai/
├── Dockerfile.fast          # Docker 构建文件
├── backend/                 # 后端代码
├── frontend/                # 前端代码
├── docker/                  # 配置文件
│   ├── nginx.conf
│   ├── supervisord.conf
│   └── start.sh
└── 每周菜谱示例.xlsx         # 示例数据（可选）
```

### 步骤 2：构建 Docker 镜像

打开 PowerShell 或 CMD，进入项目目录：

```powershell
cd E:\Downloads\AIworking\elderly_care_nutrition\elderly-nutrition-ai
```

执行构建命令：

```powershell
docker build -f Dockerfile.fast -t elderly-nutrition-ai:latest .
```

> **注意**：命令末尾的 `.` 表示当前目录，不能省略！

构建过程大约需要 10-30 分钟，取决于网络速度。构建成功后会显示：

```
 => exporting to image
 => => exporting layers
 => => writing image sha256:xxxxxx
 => => naming to docker.io/library/elderly-nutrition-ai:latest
```

### 步骤 3：本地测试

构建完成后，先在本地测试是否正常运行：

```powershell
# 运行容器
docker run -d --name elderly-nutrition-ai -p 8080:80 elderly-nutrition-ai:latest

# 查看运行状态
docker ps

# 查看日志（等待 30 秒后执行）
docker logs elderly-nutrition-ai
```

打开浏览器访问：**http://localhost:8080**

如果能看到登录页面，说明构建成功！

### 步骤 4：停止本地容器

测试完成后，停止并删除本地容器：

```powershell
docker stop elderly-nutrition-ai
docker rm elderly-nutrition-ai
```

---

## 导出镜像

### 保存为 tar 文件

```powershell
# 创建输出目录
mkdir dist

# 保存镜像
docker save elderly-nutrition-ai:latest -o dist\elderly-nutrition-ai.tar
```

生成的文件：
- `dist\elderly-nutrition-ai.tar` - 镜像文件（约 1.6GB）

### 压缩文件（可选，便于传输）

```powershell
Compress-Archive -Path 'dist\elderly-nutrition-ai.tar' -DestinationPath 'dist\elderly-nutrition-ai.zip' -Force
```

压缩后约 600-800MB，传输更快。

---

## 群晖部署

### 方法一：使用 Container Manager（推荐）

#### 步骤 1：上传镜像文件

1. 将 `elderly-nutrition-ai.tar` 复制到群晖的共享文件夹，例如：
   - `/volume1/docker/`

#### 步骤 2：导入镜像

1. 打开 **DSM 桌面** → **Container Manager**
2. 点击左侧 **映像** → **新增** → **从文件添加**
3. 选择 `elderly-nutrition-ai.tar` 文件
4. 点击 **下一步** 完成导入

#### 步骤 3：创建容器

1. 在 **映像** 页面，找到 `elderly-nutrition-ai`，点击 **启动**
2. 配置容器：

**常规设置：**
- 容器名称：`elderly-nutrition-ai`
- 勾选 **启用自动重新启动**

**端口设置：**
- 本地端口：`8080` → 容器端口：`80`

**存储空间设置：**
- 添加文件夹：`/volume1/docker/elderly-nutrition-ai/data` → 装载路径：`/app/data`
- 添加文件夹：`/volume1/docker/elderly-nutrition-ai/logs` → 装载路径：`/app/logs`

3. 点击 **完成** 创建容器

#### 步骤 4：访问应用

1. 等待 30-60 秒（首次启动需要初始化）
2. 打开浏览器访问：`http://群晖IP:8080`
3. 例如：`http://192.168.1.100:8080`

---

### 方法二：使用 SSH 命令行

#### 步骤 1：开启 SSH

1. 打开 **DSM 桌面** → **控制面板** → **终端机和 SNMP**
2. 勾选 **启用 SSH 功能**
3. 点击 **应用**

#### 步骤 2：SSH 连接到群晖

在 Windows PowerShell 或 CMD 中：

```powershell
ssh 用户名@群晖IP
# 例如：ssh admin@192.168.1.100
```

输入密码登录。

#### 步骤 3：上传并加载镜像

将 `elderly-nutrition-ai.tar` 上传到群晖的 `/volume1/docker/` 目录，然后执行：

```bash
cd /volume1/docker
sudo docker load -i elderly-nutrition-ai.tar
```

输入管理员密码。

#### 步骤 4：创建数据目录

```bash
mkdir -p /volume1/docker/elderly-nutrition-ai/data
mkdir -p /volume1/docker/elderly-nutrition-ai/logs
```

#### 步骤 5：运行容器

```bash
sudo docker run -d \
  --name elderly-nutrition-ai \
  -p 8080:80 \
  -v /volume1/docker/elderly-nutrition-ai/data:/app/data \
  -v /volume1/docker/elderly-nutrition-ai/logs:/app/logs \
  --restart unless-stopped \
  elderly-nutrition-ai:latest
```

#### 步骤 6：验证运行

```bash
# 查看容器状态
sudo docker ps

# 查看日志
sudo docker logs elderly-nutrition-ai
```

---

## 日常使用

### 首次使用配置

1. **配置大模型 API**
   - 点击左侧菜单 **"模型设置"**
   - 选择提供商（DeepSeek/Kimi/通义千问）
   - 输入 API 密钥
   - 点击 **测试** 验证连接
   - 点击 **保存**

2. **上传菜谱分析**
   - 点击 **"上传菜谱"**
   - 选择 Excel/Word/Markdown 文件
   - 系统自动解析并分析
   - 查看营养风险报告

### 数据备份

重要数据存储在映射的文件夹中：
- `/volume1/docker/elderly-nutrition-ai/data/` - 上传文件、报告、数据库
- `/volume1/docker/elderly-nutrition-ai/logs/` - 运行日志

**备份方法：**
```bash
# 在群晖上执行
sudo tar -czvf /volume1/backup/elderly-nutrition-ai-backup-$(date +%Y%m%d).tar.gz \
  /volume1/docker/elderly-nutrition-ai/data
```

### 更新镜像

如需更新到新版：

1. 在本地重新构建镜像
2. 导出新的 tar 文件
3. 在群晖上停止并删除旧容器：
   ```bash
   sudo docker stop elderly-nutrition-ai
   sudo docker rm elderly-nutrition-ai
   sudo docker rmi elderly-nutrition-ai:latest
   ```
4. 加载新镜像并重新运行

---

## 故障排除

### 问题 1：容器无法启动

**症状：** 访问页面显示错误

**排查：**
```bash
# 查看容器状态
sudo docker ps -a

# 查看日志
sudo docker logs elderly-nutrition-ai
```

**解决：**
- 检查端口 8080 是否被占用
- 检查数据目录权限是否正确

### 问题 2：API 调用失败

**症状：** 测试 API 连接失败

**排查：**
- 检查群晖是否能访问互联网
- 检查 API 密钥是否正确
- 查看后端日志：`sudo docker logs elderly-nutrition-ai`

### 问题 3：数据丢失

**症状：** 重启后配置或数据消失

**原因：** 未正确映射数据卷

**解决：** 确保运行时包含 `-v` 参数映射数据目录

### 问题 4：权限 denied

**症状：** `permission denied while trying to connect to Docker daemon`

**解决：** 使用 `sudo` 执行命令，或加入 docker 组：
```bash
sudo synogroup --add docker $USER
```

---

## 系统架构说明

```
┌─────────────────────────────────────────────────────────┐
│                    群晖 NAS (DS920+)                     │
│  ┌─────────────────────────────────────────────────┐    │
│  │              Docker 容器                         │    │
│  │  ┌─────────────┐  ┌─────────────────────────┐  │    │
│  │  │   Nginx     │  │      FastAPI 后端       │  │    │
│  │  │   (80端口)  │──│      (Python 3.11)      │  │    │
│  │  │  静态文件   │  │  - 菜谱分析             │  │    │
│  │  │  反向代理   │  │  - AI 调用              │  │    │
│  │  └─────────────┘  │  - 报告生成             │  │    │
│  │                   └─────────────────────────┘  │    │
│  │                          │                     │    │
│  │                   ┌──────┴──────┐              │    │
│  │                   │  SQLite 数据库 │            │    │
│  │                   │  食材库       │            │    │
│  │                   │  健康数据     │            │    │
│  │                   └─────────────┘              │    │
│  └─────────────────────────────────────────────────┘    │
│                          │                              │
│  ┌───────────────────────┼───────────────────────┐     │
│  │  /volume1/docker/     │                       │     │
│  │  └── elderly-nutrition-ai/                    │     │
│  │       ├── data/ ◄─────┘  持久化数据           │     │
│  │       └── logs/          日志文件             │     │
│  └───────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────┘
```

---

## 技术支持

如有问题，请检查：
1. 容器日志：`sudo docker logs elderly-nutrition-ai`
2. 系统资源：群晖 **资源监控** 套件
3. 网络连接：确保能访问大模型 API

---

**版本：** 1.0.0  
**更新日期：** 2025年2月
