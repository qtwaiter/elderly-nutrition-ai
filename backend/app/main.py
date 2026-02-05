"""
AI养老食堂菜谱营养风险评估系统 - FastAPI主应用
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import settings
from .services.data_store import DataStore
from .database import init_db, close_db

# 导入模型以确保表被创建（必须在 init_db 之前）
from .models.user import User

# 导入路由
from .routers import upload, analyze, settings as settings_router, ingredients, dishes, dishes_suggest, health_data
from .routers import auth, users


# 全局数据存储实例
data_store = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global data_store

    # 启动时初始化
    print(f"[START] 启动 {settings.APP_NAME} v{settings.APP_VERSION}")

    # 创建必要的目录
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
    os.makedirs(settings.DATA_DIR, exist_ok=True)

    # 初始化数据库
    await init_db()

    # 初始化数据存储
    data_store = DataStore(settings.DATA_DIR)
    stats = data_store.get_statistics()

    print(f"[DATA] 数据加载完成:")
    print(f"   - 食材种类: {stats['ingredients_count']}")
    print(f"   - 老人总数: {stats['elderly_count']}")
    print(f"   - 疾病类型: {stats['diseases_count']}")

    yield

    # 关闭时清理
    await close_db()
    print("[STOP] 应用关闭")


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    description="基于AI的养老机构菜谱营养风险评估系统",
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(upload.router)
app.include_router(analyze.router)
app.include_router(settings_router.router)
app.include_router(ingredients.router)
app.include_router(dishes.router)
app.include_router(dishes_suggest.router)
app.include_router(health_data.router)
app.include_router(auth.router)
app.include_router(users.router)

# 静态文件服务（前端构建文件）
frontend_dir = os.path.join(os.path.dirname(__file__), "../static")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/")
async def root():
    """根路径 - 返回前端页面"""
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "message": f"{settings.APP_NAME} API 服务运行中",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    global data_store

    if data_store is None:
        return {
            "status": "error",
            "message": "数据存储未初始化"
        }

    stats = data_store.get_statistics()

    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "data": {
            "ingredients_count": stats["ingredients_count"],
            "elderly_count": stats["elderly_count"],
            "diseases_count": stats["diseases_count"]
        }
    }


@app.get("/api/stats")
async def get_stats():
    """获取统计数据"""
    global data_store

    if data_store is None:
        raise HTTPException(status_code=503, detail="服务未就绪")

    return {
        "success": True,
        "data": data_store.get_statistics()
    }


# 错误处理
from fastapi import Request
from fastapi.responses import JSONResponse


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "服务器内部错误",
            "error": str(exc)
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
