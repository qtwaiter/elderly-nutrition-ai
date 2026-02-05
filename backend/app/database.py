"""
数据库配置和连接管理
"""
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

from .config import settings

# 转换数据库URL为异步格式
# sqlite:///app.db -> sqlite+aiosqlite:///app.db
database_url = settings.DATABASE_URL
if database_url.startswith("sqlite:///"):
    database_url = database_url.replace("sqlite:///", "sqlite+aiosqlite:///")

# 创建异步引擎
engine = create_async_engine(
    database_url,
    echo=settings.DEBUG,
    poolclass=NullPool  # 使用NullPool避免连接池问题
)

# 创建异步会话工厂
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 声明基类
Base = declarative_base()


async def get_db() -> AsyncSession:
    """
    获取数据库会话 - 依赖注入使用
    
    Usage:
        @router.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """初始化数据库 - 创建所有表"""
    # 延迟导入模型以确保 Base.metadata 包含所有表
    from .models.user import User
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[Database] 数据库表创建完成")


async def close_db():
    """关闭数据库连接"""
    await engine.dispose()
    print("[Database] 数据库连接已关闭")
