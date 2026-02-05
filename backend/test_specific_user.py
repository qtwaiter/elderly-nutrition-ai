"""
测试特定用户登录
"""
import asyncio
import httpx

async def test_user():
    """测试特定用户登录"""
    print("测试用户 qtwaiter 登录...\n")
    
    async with httpx.AsyncClient() as client:
        # 先尝试登录
        print("1. 测试登录...")
        login_response = await client.post(
            "http://localhost:8000/api/auth/login-json",
            json={
                "username": "qtwaiter",
                "password": "Wk6606999"
            }
        )
        print(f"   状态码: {login_response.status_code}")
        print(f"   响应: {login_response.text}")
        
        if login_response.status_code == 200:
            print("\n✅ 登录成功！")
        else:
            print(f"\n❌ 登录失败！")
            try:
                data = login_response.json()
                if "detail" in data:
                    print(f"   错误详情: {data['detail']}")
            except:
                pass

if __name__ == "__main__":
    asyncio.run(test_user())
