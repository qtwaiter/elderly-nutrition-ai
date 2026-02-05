"""
用户数据模型
"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Column, String, DateTime, Boolean, Integer, Enum as SQLEnum
from sqlalchemy.sql import func

from ..database import Base


class UserRole(str, Enum):
    """用户角色枚举"""
    ADMIN = "admin"           # 管理员 - 拥有所有权限
    OPERATOR = "operator"     # 操作员 - 可以进行日常操作
    VIEWER = "viewer"         # 查看者 - 只能查看数据


# 使用字符串类型而不是 Enum，避免 SQLAlchemy 枚举类型问题
class UserStatus:
    """用户状态类"""
    ACTIVE = "active"         # 正常
    INACTIVE = "inactive"     # 禁用
    LOCKED = "locked"         # 锁定
    
    @classmethod
    def values(cls):
        return [cls.ACTIVE, cls.INACTIVE, cls.LOCKED]
    
    @classmethod
    def from_value(cls, value):
        """根据值返回状态"""
        for attr in ['ACTIVE', 'INACTIVE', 'LOCKED']:
            if getattr(cls, attr) == value:
                return getattr(cls, attr)
        return cls.ACTIVE  # 默认返回 ACTIVE


class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=True)
    phone = Column(String(20), unique=True, nullable=True)
    hashed_password = Column(String(255), nullable=False)
    
    # 用户信息
    nickname = Column(String(50), nullable=True)
    avatar = Column(String(255), nullable=True)
    
    # 角色和状态 - 使用 String 类型避免枚举问题
    role = Column(String(20), default="operator", nullable=False)
    status = Column(String(20), default="active", nullable=False)
    
    # 安全相关
    login_attempts = Column(Integer, default=0)  # 登录失败次数
    last_login_at = Column(DateTime, nullable=True)
    password_changed_at = Column(DateTime, nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"
    
    def to_dict(self, include_sensitive: bool = False) -> dict:
        """转换为字典"""
        data = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "role": self.role if self.role else None,
            "status": self.status if self.status else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_sensitive:
            data["login_attempts"] = self.login_attempts
            data["password_changed_at"] = self.password_changed_at.isoformat() if self.password_changed_at else None
        
        return data
    
    def is_active(self) -> bool:
        """检查用户是否活跃"""
        return self.status == "active"
    
    def is_admin(self) -> bool:
        """检查是否是管理员"""
        return self.role == "admin"
    
    def can_manage_users(self) -> bool:
        """检查是否可以管理用户"""
        return self.role == "admin"
