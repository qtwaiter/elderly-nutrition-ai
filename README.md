# AI养老食堂菜谱营养风险评估系统

基于大语言模型的养老机构菜谱营养风险评估与优化系统。

## 功能特点

- **用户认证系统**：完整的注册、登录、登出功能
  - 支持用户名/密码认证
  - 首个注册用户自动成为管理员
  - JWT Token 认证（7天有效期）
  - 密码强度验证
  - 登录失败锁定（5次失败后锁定）
  - 用户状态管理（正常/锁定/禁用）
  - 角色权限管理（管理员/营养师/厨师/普通用户）
- **多格式支持**：支持 Excel、Word、Markdown、文本文件上传
- **智能分析**：基于大模型自动识别营养风险（高钠、高脂、高糖等）
- **个性化建议**：根据265位老人健康数据（66.8%高血压、31.3%糖尿病等）提供针对性建议
- **替代方案**：基于362种可用食材库和600+菜品库，提供具体菜品替换建议
- **报告导出**：支持 Markdown、Word、PDF 多种格式导出
- **模型灵活**：支持 DeepSeek、Kimi、Qwen、OpenAI 等多种大模型
- **菜品库管理**：支持主食、汤品、素菜、半荤、荤菜、员工餐套餐等6大类菜品管理
- **健康数据管理**：可视化展示和编辑老人健康统计数据
  - 基本统计：总人数、平均年龄、年龄范围、性别分布、年龄分布
  - 慢性病管理：17种常见疾病的增删改查
  - 膳食指南：营养指标和烹饪方式配置
- **AI菜品生成**：基于食材和老人健康数据，智能生成适合的菜品

## 快速开始

### 本地开发部署

1. 克隆仓库
```bash
git clone <repository-url>
cd elderly-nutrition-ai
```

2. 启动后端服务
```bash
cd backend
python -m venv venv311
venv311\Scripts\activate  # Windows
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

3. 启动前端服务
```bash
cd frontend
npm install
npm run dev
```

4. 访问应用
打开浏览器访问 `http://localhost:3000`

## 使用指南

### 1. 配置大模型

首次使用需要配置大模型 API：

1. 点击左侧菜单"模型设置"
2. 选择模型提供商（DeepSeek、Kimi、Qwen 等）
3. 输入 API 密钥
4. 点击"测试"验证连接
5. 保存配置

#### 获取 API 密钥

- **DeepSeek**: https://platform.deepseek.com/
- **Kimi (Moonshot)**: https://platform.moonshot.cn/
- **Qwen (通义千问)**: https://dashscope.aliyun.com/

### 2. 上传菜谱

1. 点击"上传菜谱"
2. 选择上传方式：
   - **文件上传**：拖拽或点击上传 Excel/Word/Markdown/文本文件
   - **文本输入**：直接粘贴菜谱内容
3. 系统自动解析菜谱结构
4. 确认解析结果后点击"开始分析"

### 3. 查看分析报告

分析完成后，系统会生成包含以下内容的报告：

- **核心结论**：三大共性营养风险和主要营养缺陷
- **风险等级评估**：风险类别、等级、影响人群比例
- **详细分析**：现状、风险、改进建议
- **替代菜品**：具体的替换方案和烹饪方法
- **执行清单**：可操作的改进措施

### 4. 导出报告

点击"下载报告"按钮，选择格式：
- Markdown（.md）
- Word 文档（.docx）
- PDF 文档（.pdf）

### 5. 健康数据管理

系统提供专门的健康数据管理页面，支持：

#### 基本统计
- 查看和编辑在院老人总人数、平均年龄、年龄范围
- 编辑性别分布（女性/男性人数和占比）
- 编辑年龄分布（支持动态添加/删除年龄段）
- 可视化展示性别分布和年龄分布图表

#### 慢性病管理
- 查看所有慢性病列表（17种常见疾病）
- 添加新的慢性病类型
- 编辑现有疾病数据（患病人数、占比、风险等级、饮食要求）
- 删除不再需要的疾病

#### 膳食指南
- 查看和编辑各项营养指标限制
- 配置推荐和限制的烹饪方式

#### 营养挑战
- 查看关键营养挑战列表
- 了解受影响人群和饮食要求

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (Vue 3)                          │
│                   Element Plus UI 组件                       │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP/WebSocket
┌────────────────────────▼────────────────────────────────────┐
│                     后端 (FastAPI)                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  文件解析    │  │  LLM 调用   │  │     报告生成         │  │
│  │  - Excel    │  │  - DeepSeek │  │  - Markdown         │  │
│  │  - Word     │  │  - Kimi     │  │  - Word             │  │
│  │  - Markdown │  │  - Qwen     │  │  - PDF              │  │
│  └─────────────┘  └──────┬──────┘  └─────────────────────┘  │
│                          │                                   │
│  ┌───────────────────────┴───────────────────────────────┐  │
│  │                    固定数据                             │  │
│  │  - 食材库 (362种)  - 健康数据 (265人)  - 疾病分布        │  │
│  │  - 智能解析API - 数据可视化                           │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 数据说明

### 食材库
- **来源**：2025年11-12月食堂采购数据
- **数量**：362种唯一食材
- **分类**：蔬菜、肉类、海鲜、豆制品、干货调料、米面杂粮等

### 菜品库
- **来源**：食堂实际供应菜品汇总
- **数量**：600+ 道菜品
- **分类**：
  - 主食类（85道）：粥、饭、面条、糕点等
  - 汤品类（100道）：排骨汤、鸡汤、蔬菜汤等
  - 素菜类（150道）：炒蔬菜、凉拌菜、豆腐制品等
  - 半荤类（55道）：肉丝炒蔬菜、蛋类菜品等
  - 荤菜类（180道）：红烧肉、清蒸鱼、炒肉片等
  - 员工餐套餐（25道）：完整套餐组合
- **标签体系**：
  - 🟢 推荐（recommended）：适合老年人日常食用
  - 🟡 适量（moderate）：建议适量食用
  - 🟠 限制（limited）：高油高盐，需控制
  - 🔴 不建议（not_recommended）：高油高脂或不易消化

### 健康数据
- **在院老人**：265人
- **平均年龄**：82.3岁
- **主要疾病**：
  - 高血压：66.8%（177人）
  - 糖尿病：31.3%（83人）
  - 心脑血管疾病：42.3%
  - 认知障碍：17.0%
- **17种慢性病**：高血压、糖尿病、脑卒中、冠心病、认知障碍、骨质疏松、高脂血症、帕金森病、呼吸系统疾病、慢性肾病、贫血、甲状腺疾病、胃肠道疾病、恶性肿瘤、痛风、抑郁/焦虑、低血压

**数据更新方式**：
在"健康数据"页面直接编辑各项数据：
- 基本统计：点击"编辑"按钮，可修改所有统计数据
- 慢性病：使用"添加"、"编辑"、"删除"按钮管理
- 膳食指南：点击"编辑"按钮修改配置

## 环境变量

| 变量名 | 说明 | 默认值 |
|-------|------|-------|
| `DEBUG` | 调试模式 | `false` |
| `HOST` | 监听地址 | `0.0.0.0` |
| `PORT` | 监听端口 | `8000` |
| `DATA_DIR` | 数据目录 | `/app/data` |
| `UPLOAD_DIR` | 上传文件目录 | `/app/uploads` |
| `OUTPUT_DIR` | 输出文件目录 | `/app/outputs` |
| `DATABASE_URL` | 数据库URL | `sqlite:///app/db/app.db` |
| `DEFAULT_LLM_PROVIDER` | 默认LLM提供商 | `deepseek` |
| `DEFAULT_LLM_API_KEY` | 默认API密钥 | `None` |
| `DEFAULT_LLM_MODEL` | 默认模型 | `deepseek-chat` |

## 目录结构

```
elderly-nutrition-ai/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── main.py         # FastAPI主应用
│   │   ├── models.py       # 数据模型
│   │   ├── config.py       # 配置管理
│   │   ├── routers/        # API路由
│   │   │   ├── upload.py       # 文件上传
│   │   │   ├── analyze.py      # 分析API
│   │   │   ├── settings.py     # 模型设置
│   │   │   ├── ingredients.py  # 食材管理
│   │   │   ├── dishes.py       # 菜品管理
│   │   │   ├── dishes_suggest.py  # 菜品建议
│   │   │   └── health_data.py  # 健康数据管理 ⭐ 新增
│   │   └── services/       # 业务逻辑
│   │       ├── llm_client.py   # LLM客户端
│   │       ├── file_parser.py  # 文件解析
│   │       └── report_generator.py  # 报告生成
│   ├── data/               # 固定数据
│   │   ├── ingredients.json    # 食材库
│   │   ├── health_data.json    # 健康数据
│   │   └── dishes.json         # 菜品库
│   └── requirements.txt
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── views/         # 页面组件
│   │   │   ├── Home.vue       # 首页
│   │   │   ├── Upload.vue     # 上传菜谱
│   │   │   ├── Analysis.vue   # 分析报告
│   │   │   ├── Settings.vue   # 模型设置
│   │   │   ├── Ingredients.vue # 食材管理
│   │   │   ├── Dishes.vue     # 菜品管理
│   │   │   ├── DishSuggest.vue # 菜品建议
│   │   │   └── HealthData.vue  # 健康数据管理
│   │   ├── stores/        # Pinia状态管理
│   │   ├── App.vue
│   │   └── main.js
│   └── package.json
├── data/                   # 数据目录（运行后生成）
│   ├── uploads/           # 上传文件
│   ├── outputs/           # 生成的报告
│   └── db/                # 数据库
└── README.md
```

## API 文档

启动服务后访问：
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### API端点

#### 认证API (Auth)
| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/auth/register` | 用户注册 |
| POST | `/api/auth/login` | 用户登录 (OAuth2表单格式) |
| POST | `/api/auth/login-json` | 用户登录 (JSON格式) |
| POST | `/api/auth/logout` | 登出 |
| GET | `/api/auth/me` | 获取当前用户信息 |
| PUT | `/api/auth/me` | 更新当前用户资料 |
| POST | `/api/auth/change-password` | 修改密码 |
| GET | `/api/auth/check` | 检查登录状态 |

#### 用户管理API (Users)
| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/users` | 获取用户列表 |
| GET | `/api/users/roles` | 获取所有角色定义 |
| GET | `/api/users/statuses` | 获取所有状态定义 |
| POST | `/api/users` | 创建用户 (管理员) |
| GET | `/api/users/{user_id}` | 获取单个用户详情 |
| PUT | `/api/users/{user_id}` | 更新用户信息 |
| DELETE | `/api/users/{user_id}` | 删除用户 |
| POST | `/api/users/{user_id}/reset-password` | 重置用户密码 |
| POST | `/api/users/{user_id}/unlock` | 解锁用户 |

#### 健康数据管理API
- `GET /api/health-data/` - 获取完整健康数据
- `GET /api/health-data/summary` - 获取摘要信息
- `PUT /api/health-data/` - 更新健康数据（支持基本统计、性别分布、年龄分布）
- `GET /api/health-data/diseases` - 获取慢性病列表
- `POST /api/health-data/diseases/add` - 添加慢性病
- `DELETE /api/health-data/diseases/{name}` - 删除慢性病
- `PUT /api/health-data/guidelines` - 更新膳食指南

#### 食材管理API (Ingredients)
| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/ingredients` | 获取食材列表（分页、筛选、搜索） |
| GET | `/api/ingredients/all` | 获取所有食材 |
| GET | `/api/ingredients/{name}` | 获取单个食材详情 |
| GET | `/api/ingredients/categories` | 获取所有分类 |
| GET | `/api/ingredients/tags` | 获取所有标签 |
| GET | `/api/ingredients/stats` | 获取统计信息 |
| POST | `/api/ingredients` | 创建新食材 |
| PUT | `/api/ingredients/{name}` | 更新食材 |
| DELETE | `/api/ingredients/{name}` | 删除食材 |
| POST | `/api/ingredients/import` | 批量导入食材 |
| GET | `/api/ingredients/export` | 导出食材数据（JSON格式） |
| GET | `/api/ingredients/backups` | 获取备份列表 |
| POST | `/api/ingredients/backup` | 创建备份 |
| POST | `/api/ingredients/restore?file_path=xxx` | 从备份恢复 |

#### 菜品管理API (Dishes)
| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/dishes` | 获取菜品列表（分页、筛选、搜索） |
| GET | `/api/dishes/{name}` | 获取单个菜品详情 |
| GET | `/api/dishes/categories` | 获取所有分类 |
| GET | `/api/dishes/tags` | 获取所有标签 |
| GET | `/api/dishes/stats` | 获取统计信息 |
| POST | `/api/dishes` | 创建新菜品 |
| PUT | `/api/dishes/{name}` | 更新菜品 |
| DELETE | `/api/dishes/{name}` | 删除菜品 |
| GET | `/api/dishes/export` | 导出菜品数据（JSON格式） |
| GET | `/api/dishes/backups` | 获取备份列表 |
| POST | `/api/dishes/backup` | 创建备份 |
| POST | `/api/dishes/restore?file_path=xxx` | 从备份恢复 |

## 常见问题

### Q: 如何更新食材库或健康数据？

A: 有两种方式：
1. **手动编辑**：在"健康数据"页面直接编辑各项数据
   - 基本统计：点击"编辑"按钮，可修改总人数、平均年龄、性别分布、年龄分布等
   - 慢性病管理：使用"添加慢性病"按钮或表格中的"编辑"/"删除"按钮
   - 膳食指南：点击"编辑"按钮修改营养指标和烹饪方式
2. **直接编辑文件**：编辑 `backend/data/health_data.json`，修改后刷新页面即可生效

### Q: 支持哪些大模型？

A: 支持所有 OpenAI API 格式的大模型，包括：
- DeepSeek
- Kimi (Moonshot)
- 通义千问 (Qwen)
- OpenAI GPT 系列
- 自定义 OpenAI 兼容 API

### Q: 文件大小限制是多少？

A: 默认限制为 10MB，可在配置中调整。

### Q: 如何备份数据？

A: 备份 `data/` 目录即可，包含上传的文件、生成的报告和数据库。

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提交 Issue 或 Pull Request。
