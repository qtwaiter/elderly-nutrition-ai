"""
安全相关工具函数
包含密码哈希、JWT Token 生成和验证
"""
import asyncio
import functools
from datetime import datetime, timedelta
from typing import Optional, Union

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.user import User, UserStatus
from ..config import settings

# OAuth2 密码模式
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
    scheme_name="JWT"
)

# JWT 配置
SECRET_KEY = getattr(settings, 'SECRET_KEY', None)
if not SECRET_KEY:
    SECRET_KEY = "elderly-nutrition-ai-secret-key-change-in-production"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7  # Token 有效期 7 天


class TokenData(BaseModel):
    """Token 数据"""
    user_id: Optional[str] = None
    username: Optional[str] = None


class Token(BaseModel):
    """Token 响应"""
    access_token: str
    token_type: str
    expires_in: int
    user: Optional[dict] = None


def _encode_password(password: str) -> bytes:
    """将密码编码为 bytes"""
    if isinstance(password, str):
        return password.encode('utf-8')
    return password


async def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码（异步版本）
    
    Args:
        plain_password: 明文密码
        hashed_password: 哈希后的密码
    
    Returns:
        是否匹配
    """
    plain_bytes = _encode_password(plain_password)
    hash_bytes = _encode_password(hashed_password)
    
    # bcrypt 限制密码长度最多 72 字节
    if len(plain_bytes) > 72:
        plain_bytes = plain_bytes[:72]
    
    # 在线程池中运行同步的 bcrypt 函数
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, functools.partial(bcrypt.checkpw, plain_bytes, hash_bytes))


async def get_password_hash(password: str) -> str:
    """
    获取密码哈希（异步版本）
    
    Args:
        password: 明文密码
    
    Returns:
        哈希后的密码字符串
    """
    password_bytes = _encode_password(password)
    
    # bcrypt 限制密码长度最多 72 字节
    if len(password_bytes) > 72:
        password_bytes = password_bytes[:72]
    
    # 在线程池中运行同步的 bcrypt 函数
    loop = asyncio.get_running_loop()
    salt = await loop.run_in_executor(None, functools.partial(bcrypt.gensalt, rounds=12))
    hashed = await loop.run_in_executor(None, functools.partial(bcrypt.hashpw, password_bytes, salt))
    return hashed.decode('utf-8')


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    创建 JWT Access Token
    
    Args:
        data: 要编码的数据
        expires_delta: 过期时间增量
    
    Returns:
        JWT Token 字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return encoded_jwt


def verify_token(token: str) -> Optional[TokenData]:
    """
    验证 JWT Token
    
    Args:
        token: JWT Token 字符串
    
    Returns:
        TokenData 如果验证成功，否则 None
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        
        if user_id is None:
            return None
        
        return TokenData(user_id=user_id, username=username)
    except JWTError:
        return None


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    获取当前用户 - 依赖注入使用
    
    Args:
        token: JWT Token
        db: 数据库会话
    
    Returns:
        User 对象
    
    Raises:
        HTTPException: 如果认证失败
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token_data = verify_token(token)
    if token_data is None or token_data.user_id is None:
        raise credentials_exception
    
    # 查询用户
    result = await db.execute(select(User).where(User.id == token_data.user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用或锁定"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前活跃用户
    
    Args:
        current_user: 当前用户
    
    Returns:
        User 对象
    """
    if not current_user.is_active():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户未激活"
        )
    return current_user


async def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    要求管理员权限
    
    Args:
        current_user: 当前用户
    
    Returns:
        User 对象
    
    Raises:
        HTTPException: 如果不是管理员
    """
    if not current_user.is_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    return current_user


# 别名，方便导入
require_auth = get_current_user
