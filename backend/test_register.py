"""
测试注册功能
"""
import asyncio
import httpx
import sys
import os

async def test_register():
    """测试注册功能"""
    print("测试注册功能...\n")
    
    try:
        async with httpx.AsyncClient() as client:
            # 测试注册
            response = await client.post(
                "http://localhost:8000/api/auth/register",
                json={
                    "username": "testuser123",
                    "password": "test123456",
                    "nickname": "测试用户",
                    "email": "test123@example.com"
                }
            )
            print(f"注册响应状态码: {response.status_code}")
            print(f"注册响应内容: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    print("\n注册成功！")
                    print(f"用户信息: {data.get('data', {}).get('user')}")
                else:
                    print(f"\n注册失败: {data.get('detail')}")
            else:
                print(f"\n注册失败: {response.status_code}")
                
    except Exception as e:
        print(f"连接后端失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_register())
