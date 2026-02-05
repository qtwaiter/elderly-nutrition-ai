"""测试食材 API"""
import json
import sys
import os

# 添加 app 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# 测试各个 API 端点
print("=== 测试食材 API ===\n")

# 测试 /ingredients/export
print("1. 测试 GET /api/ingredients/export")
response = client.get("/api/ingredients/export")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")

# 测试 /ingredients/backups
print("2. 测试 GET /api/ingredients/backups")
response = client.get("/api/ingredients/backups")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")

# 测试 /ingredients/backup
print("3. 测试 POST /api/ingredients/backup")
response = client.post("/api/ingredients/backup")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")

print("=== 测试菜品 API ===\n")

# 测试 /dishes/export
print("4. 测试 GET /api/dishes/export")
response = client.get("/api/dishes/export")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")

# 测试 /dishes/backups
print("5. 测试 GET /api/dishes/backups")
response = client.get("/api/dishes/backups")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")

# 测试 /dishes/backup
print("6. 测试 POST /api/dishes/backup")
response = client.post("/api/dishes/backup")
print(f"   状态码: {response.status_code}")
print(f"   响应: {response.json()}\n")
