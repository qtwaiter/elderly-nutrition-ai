import requests
import json

# 测试API
r = requests.get('http://localhost:8000/api/ingredients?page=1&page_size=5')
print("Status:", r.status_code)
print("Response:", json.dumps(r.json(), ensure_ascii=False, indent=2))
