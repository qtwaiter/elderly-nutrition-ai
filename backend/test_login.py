"""
测试登录功能的脚本
"""
import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_login():
    """测试登录功能"""
    from app.database import async_session_maker
    from app.models.user import User
    from app.core.security import verify_password, get_password_hash
    from sqlalchemy import select
    
    print("测试登录功能...\n")
    
    async with async_session_maker() as session:
        # 检查是否有用户
        result = await session.execute(select(User))
        users = result.scalars().all()
        
        if len(users) == 0:
            print("没有用户，需要先注册一个测试用户")
            
            # 创建一个测试用户
            test_user = User(
                username="testuser",
                hashed_password=get_password_hash("test123456"),
                nickname="测试用户",
                email="test@example.com",
                role="admin",  # 第一个用户
                status="active",
                login_attempts=0
            )
            session.add(test_user)
            await session.commit()
            await session.refresh(test_user)
            print(f"已创建测试用户: {test_user.username}")
            print(f"  ID: {test_user.id}")
            print(f"  状态: {test_user.status}")
            print(f"  角色: {test_user.role}")
            print(f"  登录失败次数: {test_user.login_attempts}")
        
        # 验证用户可以登录
        result = await session.execute(select(User))
        users = result.scalars().all()
        
        for user in users:
            print(f"\n测试用户: {user.username}")
            print(f"  状态: {user.status}")
            print(f"  登录失败次数: {user.login_attempts}")
            
            # 验证密码
            test_pass = "test123456"
            is_valid = verify_password(test_pass, user.hashed_password)
            print(f"  密码验证: {'通过' if is_valid else '失败'}")
            
            if is_valid and user.status == "active":
                print("  -> 用户可以登录！")
            else:
                print("  -> 用户无法登录")
                if user.status != "active":
                    print("    原因: 用户状态不是 active")
                if not is_valid:
                    print("    原因: 密码验证失败")
        
        print("\n测试完成！")

if __name__ == "__main__":
    asyncio.run(test_login())
