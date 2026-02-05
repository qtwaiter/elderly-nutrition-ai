"""
用户管理路由 (管理员功能)
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.user import User, UserRole, UserStatus
from ..core.security import require_admin, get_current_user, get_password_hash

router = APIRouter(prefix="/api/users", tags=["用户管理"])


# ============ 请求模型 ============

class CreateUserRequest(BaseModel):
    """创建用户请求 (管理员)"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=50)
    nickname: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    role: str = Field(default="operator")
    status: str = Field(default="active")


class UpdateUserRequest(BaseModel):
    """更新用户请求 (管理员)"""
    nickname: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    role: Optional[str] = None
    status: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    """重置密码请求"""
    new_password: str = Field(..., min_length=6, max_length=50)


class UserListQuery(BaseModel):
    """用户列表查询参数"""
    keyword: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


# ============ 辅助函数 ============

async def get_user_by_id(db: AsyncSession, user_id: str) -> Optional[User]:
    """根据ID获取用户"""
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


# ============ 路由 ============

@router.get("")
async def list_users(
    keyword: Optional[str] = Query(None, description="搜索关键词(用户名/昵称/邮箱)"),
    role: Optional[str] = Query(None, description="角色筛选"),
    status: Optional[str] = Query(None, description="状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户列表 (管理员)
    
    - 支持按关键词搜索用户名、昵称、邮箱
    - 支持按角色和状态筛选
    - 分页返回
    """
    # 构建查询条件
    conditions = []
    
    # 处理空字符串为 None
    keyword = keyword if keyword else None
    role = role if role else None
    status = status if status else None
    
    if keyword:
        keyword_filter = or_(
            User.username.contains(keyword),
            User.nickname.contains(keyword),
            User.email.contains(keyword)
        )
        conditions.append(keyword_filter)
    
    if role:
        # 直接使用字符串匹配
        if role in ["admin", "operator", "viewer"]:
            conditions.append(User.role == role)
    
    if status:
        # 直接使用字符串匹配
        if status in ["active", "inactive", "locked"]:
            conditions.append(User.status == status)
    
    # 构建查询
    query = select(User)
    if conditions:
        query = query.where(and_(*conditions))
    
    # 统计总数
    count_query = select(User)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    
    # 排序和分页
    query = query.order_by(desc(User.created_at))
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    # 执行查询
    result = await db.execute(query)
    users = result.scalars().all()
    
    # 获取总数
    count_result = await db.execute(count_query)
    total = len(count_result.scalars().all())
    
    return {
        "success": True,
        "data": {
            "items": [user.to_dict() for user in users],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size
        }
    }


@router.get("/roles")
async def get_roles(current_user: User = Depends(require_admin)):
    """获取所有角色定义"""
    return {
        "success": True,
        "data": [
            {"value": "admin", "label": "管理员", "description": "拥有所有权限"},
            {"value": "operator", "label": "操作员", "description": "可以进行日常操作"},
            {"value": "viewer", "label": "查看者", "description": "只能查看数据"}
        ]
    }


@router.get("/statuses")
async def get_statuses(current_user: User = Depends(require_admin)):
    """获取所有状态定义"""
    return {
        "success": True,
        "data": [
            {"value": "active", "label": "正常", "description": "用户可以正常登录"},
            {"value": "inactive", "label": "禁用", "description": "用户已被禁用"},
            {"value": "locked", "label": "锁定", "description": "登录失败次数过多被锁定"}
        ]
    }


@router.post("")
async def create_user(
    request: CreateUserRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    创建用户 (管理员)
    
    - 管理员可以指定角色
    - 密码长度至少6位
    """
    # 检查用户名是否已存在
    result = await db.execute(select(User).where(User.username == request.username))
    if result.scalar_one_or_none():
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
    
    # 处理空字符串
    email = request.email if request.email else None
    phone = request.phone if request.phone else None
    nickname = request.nickname if request.nickname else None
    
    # 转换角色和状态 - 使用字符串
    role = request.role if request.role in ["admin", "operator", "viewer"] else "operator"
    user_status = request.status if request.status in ["active", "inactive", "locked"] else "active"
    
    # 创建用户
    user = User(
        username=request.username,
        hashed_password=await get_password_hash(request.password),
        nickname=nickname or request.username,
        email=email,
        phone=phone,
        role=role,
        status=user_status,
        password_changed_at=datetime.utcnow()
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return {
        "success": True,
        "message": "用户创建成功",
        "data": user.to_dict()
    }


@router.get("/{user_id}")
async def get_user(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """获取单个用户详情 (管理员)"""
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return {
        "success": True,
        "data": user.to_dict(include_sensitive=True)
    }


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    更新用户信息 (管理员)
    
    - 不能修改自己的角色（防止误操作）
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 防止修改自己的角色
    if user.id == current_user.id and request.role and request.role != user.role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能修改自己的角色"
        )
    
    # 更新字段
    if request.nickname is not None:
        user.nickname = request.nickname if request.nickname else user.username
    if request.email is not None:
        email = request.email if request.email else None
        # 检查邮箱是否已被其他用户使用
        if email and email != user.email:
            result = await db.execute(
                select(User).where(
                    and_(User.email == email, User.id != user.id)
                )
            )
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="邮箱已被其他用户使用"
                )
        user.email = email
    if request.phone is not None:
        phone = request.phone if request.phone else None
        # 检查手机号是否已被其他用户使用
        if phone and phone != user.phone:
            result = await db.execute(
                select(User).where(
                    and_(User.phone == phone, User.id != user.id)
                )
            )
            if result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="手机号已被其他用户使用"
                )
        user.phone = phone
    if request.role is not None:
        # 使用字符串直接赋值
        if request.role in ["admin", "operator", "viewer"]:
            user.role = request.role
    if request.status is not None:
        # 使用字符串直接赋值
        if request.status in ["active", "inactive", "locked"]:
            user.status = request.status
            # 解锁时重置登录失败次数
            if request.status == "active":
                user.login_attempts = 0
    
    await db.commit()
    await db.refresh(user)
    
    return {
        "success": True,
        "message": "用户更新成功",
        "data": user.to_dict()
    }


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    删除用户 (管理员)
    
    - 不能删除自己
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 不能删除自己
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己"
        )
    
    await db.delete(user)
    await db.commit()
    
    return {
        "success": True,
        "message": "用户删除成功"
    }


@router.post("/{user_id}/reset-password")
async def reset_password(
    user_id: str,
    request: ResetPasswordRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    重置用户密码 (管理员)
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    # 重置密码
    user.hashed_password = await get_password_hash(request.new_password)
    user.password_changed_at = datetime.utcnow()
    user.login_attempts = 0  # 重置登录失败次数
    
    await db.commit()
    
    return {
        "success": True,
        "message": "密码重置成功"
    }


@router.post("/{user_id}/unlock")
async def unlock_user(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    解锁被锁定的用户
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    user.status = "active"
    user.login_attempts = 0
    await db.commit()
    
    return {
        "success": True,
        "message": "用户已解锁"
    }
