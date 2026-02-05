"""
详细测试登录功能
"""
import asyncio
import httpx
import sys
import os

async def test_login():
    """测试登录功能"""
    print("测试登录功能...\n")
    
    async with httpx.AsyncClient() as client:
        # 先注册一个用户
        print("1. 注册用户...")
        reg_response = await client.post(
            "http://localhost:8000/api/auth/register",
            json={
                "username": "testlogin2",
                "password": "test123456",
                "nickname": "测试登录"
            }
        )
        print(f"   注册状态码: {reg_response.status_code}")
        print(f"   注册响应: {reg_response.text}")
        
        if reg_response.status_code != 200:
            print("\n注册失败，测试终止")
            return
        
        print("\n2. 测试登录...")
        login_response = await client.post(
            "http://localhost:8000/api/auth/login-json",
            json={
                "username": "testlogin2",
                "password": "test123456"
            }
        )
        print(f"   登录状态码: {login_response.status_code}")
        print(f"   登录响应: {login_response.text}")
        
        if login_response.status_code == 200:
            print("\n✅ 登录成功！")
        else:
            print(f"\n❌ 登录失败！")

if __name__ == "__main__":
    asyncio.run(test_login())
