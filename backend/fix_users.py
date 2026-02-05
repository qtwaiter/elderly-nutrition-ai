"""
修复用户登录问题的脚本
"""
import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def fix_users():
    """解锁所有用户并重置登录失败次数"""
    from app.database import async_session_maker, init_db
    from app.models.user import User
    from sqlalchemy import select
    
    print("正在初始化数据库...")
    await init_db()
    
    async with async_session_maker() as session:
        # 获取所有用户
        result = await session.execute(select(User))
        users = result.scalars().all()
        
        print(f"找到 {len(users)} 个用户")
        
        for user in users:
            print(f"\n用户: {user.username}")
            print(f"  状态: {user.status}")
            print(f"  登录失败次数: {user.login_attempts}")
            
            # 解锁用户并重置失败次数
            if user.status != "active":
                print(f"  -> 解锁用户...")
                user.status = "active"
            
            if user.login_attempts and user.login_attempts > 0:
                print(f"  -> 重置登录失败次数")
                user.login_attempts = 0
        
        await session.commit()
        print("\n所有用户已解锁，登录失败次数已重置！")
        
        # 显示修复后的状态
        print("\n修复后的用户状态:")
        result = await session.execute(select(User))
        users = result.scalars().all()
        for user in users:
            print(f"  {user.username}: status={user.status}, login_attempts={user.login_attempts}")

if __name__ == "__main__":
    asyncio.run(fix_users())
