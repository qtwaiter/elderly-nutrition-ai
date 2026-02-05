import asyncio
from app.database import async_session_maker
from app.models.user import User, UserRole, UserStatus
from app.core.security import get_password_hash, verify_password
from sqlalchemy import select

async def test():
    async with async_session_maker() as session:
        # 创建新用户
        username = "testuser99"
        password = "password123"
        
        # 先检查用户是否存在
        result = await session.execute(select(User).where(User.username == username))
        existing = result.scalar_one_or_none()
        if existing:
            print(f"User {username} already exists")
            await session.delete(existing)
            await session.commit()
            print(f"Deleted existing user")
        
        # 创建用户
        hashed = get_password_hash(password)
        print(f"Creating user with password: {password}")
        print(f"Hash: {hashed}")
        
        user = User(
            username=username,
            hashed_password=hashed,
            nickname="Test User 99",
            role=UserRole.OPERATOR,
            status=UserStatus.ACTIVE,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        print(f"User created: {user.username}")
        
        # 立即验证
        result = await session.execute(select(User).where(User.username == username))
        fetched = result.scalar_one_or_none()
        print(f"Fetched hash: {fetched.hashed_password}")
        print(f"Hashes match: {fetched.hashed_password == hashed}")
        
        # 验证密码
        verify_result = verify_password(password, fetched.hashed_password)
        print(f"Verify result: {verify_result}")

asyncio.run(test())
