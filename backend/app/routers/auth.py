"""
用户认证路由
处理登录、注册、获取当前用户信息等
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, EmailStr, field_validator
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.user import User, UserRole, UserStatus
from ..core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_DAYS
)

router = APIRouter(prefix="/api/auth", tags=["认证"])


# ============ 请求模型 ============

class UserRegisterRequest(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=50, description="密码")
    nickname: Optional[str] = Field(default=None, max_length=50, description="昵称")
    email: Optional[str] = Field(default=None, max_length=100, description="邮箱")
    phone: Optional[str] = Field(default=None, max_length=20, description="手机号")
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        """验证用户名"""
        if not v:
            raise ValueError('用户名不能为空')
        # 只允许字母、数字、下划线和中文
        import re
        if not re.match(r'^[\u4e00-\u9fa5a-zA-Z0-9_]+$', v):
            raise ValueError('用户名只能包含字母、数字、下划线和中文')
        return v
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """验证密码强度"""
        if len(v) < 6:
            raise ValueError('密码长度至少6位')
        return v


class UserLoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class ChangePasswordRequest(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., description="旧密码")
    new_password: str = Field(..., min_length=6, description="新密码")


class UpdateProfileRequest(BaseModel):
    """更新个人资料请求"""
    nickname: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    avatar: Optional[str] = Field(default=None, max_length=255)


# ============ 响应模型 ============

class UserResponse(BaseModel):
    """用户响应"""
    id: str
    username: str
    nickname: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    avatar: Optional[str]
    role: str
    status: str
    last_login_at: Optional[str]
    created_at: str


class LoginResponse(BaseModel):
    """登录响应"""
    success: bool
    message: str
    data: Optional[dict] = None


# ============ 辅助函数 ============

async def get_user_by_username(db: AsyncSession, username: str) -> Optional[User]:
    """根据用户名获取用户"""
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


async def authenticate_user(db: AsyncSession, username: str, password: str) -> Optional[User]:
    """
    验证用户凭据
    
    Returns:
        用户对象如果验证成功，否则 None
    """
    user = await get_user_by_username(db, username)
    if not user:
        return None
    
    if not await verify_password(password, user.hashed_password):
        # 增加登录失败次数
        user.login_attempts = (user.login_attempts or 0) + 1
        if user.login_attempts >= 5:
            user.status = "locked"
        await db.commit()
        return None
    
    # 检查用户状态
    if user.status not in ["active", None]:
        return None
    
    # 登录成功，重置登录失败次数并更新时间
    user.login_attempts = 0
    user.last_login_at = datetime.utcnow()
    await db.commit()
    await db.refresh(user)  # 刷新用户以避免会话过期问题
    
    return user


# ============ 路由 ============

@router.post("/register", response_model=LoginResponse)
async def register(
    request: UserRegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    用户注册
    
    - 第一个注册的用户自动成为管理员
    - 后续注册的用户为普通操作员
    """
    # 检查用户名是否已存在
    existing_user = await get_user_by_username(db, request.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )
    
    # 检查邮箱是否已存在
    if request.email:
        result = await db.execute(select(User).where(User.email == request.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被使用"
            )
    
    # 检查是否为第一个用户（自动设为管理员）
    result = await db.execute(select(User))
    users = result.scalars().all()
    is_first_user = len(users) == 0
    
    # 创建用户 - 使用字符串值
    user = User(
        username=request.username,
        hashed_password=await get_password_hash(request.password),
        nickname=request.nickname or request.username,
        email=request.email,
        phone=request.phone,
        role="admin" if is_first_user else "operator",
        status="active",
        password_changed_at=datetime.utcnow()
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # 创建访问令牌 - role 现在是字符串
    access_token = create_access_token(
        data={"sub": user.id, "username": user.username, "role": user.role}
    )
    
    return {
        "success": True,
        "message": "注册成功",
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            "user": user.to_dict()
        }
    }


@router.post("/login", response_model=LoginResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录 (OAuth2 密码模式)
    
    - 使用表单格式提交: username=xxx&password=xxx
    """
    user = await authenticate_user(db, form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 创建访问令牌 - role 现在是字符串
    access_token = create_access_token(
        data={"sub": user.id, "username": user.username, "role": user.role}
    )
    
    return {
        "success": True,
        "message": "登录成功",
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            "user": user.to_dict()
        }
    }


@router.post("/login-json", response_model=LoginResponse)
async def login_json(
    request: UserLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录 (JSON 格式)
    
    - 使用 JSON 格式提交: {"username": "xxx", "password": "xxx"}
    """
    user = await authenticate_user(db, request.username, request.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 创建访问令牌 - role 现在是字符串
    access_token = create_access_token(
        data={"sub": user.id, "username": user.username, "role": user.role}
    )
    
    return {
        "success": True,
        "message": "登录成功",
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            "user": user.to_dict()
        }
    }


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return {
        "success": True,
        "data": current_user.to_dict()
    }


@router.put("/me")
async def update_me(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新当前用户信息"""
    if request.nickname is not None:
        current_user.nickname = request.nickname
    if request.email is not None:
        # 检查邮箱是否已被其他用户使用
        if request.email != current_user.email:
            result = await db.execute(
                select(User).where(
                    and_(User.email == request.email, User.id != current_user.id)
                )
            )
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="邮箱已被其他用户使用"
                )
        current_user.email = request.email
    if request.phone is not None:
        # 检查手机号是否已被其他用户使用
        if request.phone != current_user.phone:
            result = await db.execute(
                select(User).where(
                    and_(User.phone == request.phone, User.id != current_user.id)
                )
            )
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="手机号已被其他用户使用"
                )
        current_user.phone = request.phone
    if request.avatar is not None:
        current_user.avatar = request.avatar
    
    await db.commit()
    await db.refresh(current_user)
    
    return {
        "success": True,
        "message": "更新成功",
        "data": current_user.to_dict()
    }


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """修改密码"""
    # 验证旧密码
    if not await verify_password(request.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="旧密码错误"
        )
    
    # 更新密码
    current_user.hashed_password = await get_password_hash(request.new_password)
    current_user.password_changed_at = datetime.utcnow()
    await db.commit()
    
    return {
        "success": True,
        "message": "密码修改成功"
    }


@router.post("/logout")
async def logout():
    """登出 (前端删除 Token 即可)"""
    return {
        "success": True,
        "message": "登出成功"
    }


@router.get("/check")
async def check_auth(current_user: User = Depends(get_current_user)):
    """检查登录状态"""
    return {
        "success": True,
        "data": {
            "authenticated": True,
            "user": current_user.to_dict()
        }
    }
