"""
固定数据存储服务
管理食材库和健康数据
"""
import json
import os
from typing import Dict, List, Any, Optional
from pathlib import Path


class DataStore:
    """数据存储类"""

    _instance = None
    _data = {
        "ingredients": None,
        "health_data": None
    }

    def __new__(cls, data_dir: str = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, data_dir: str = None):
        if self._initialized:
            return

        self.data_dir = data_dir or os.path.join(os.path.dirname(__file__), "../../data")
        self._load_all_data()
        self._initialized = True

    def _load_all_data(self):
        """加载所有数据"""
        self._load_ingredients()
        self._load_health_data()

    def _load_ingredients(self):
        """加载食材数据"""
        try:
            file_path = os.path.join(self.data_dir, "ingredients.json")
            with open(file_path, 'r', encoding='utf-8') as f:
                self._data["ingredients"] = json.load(f)
        except Exception as e:
            print(f"加载食材数据失败: {e}")
            self._data["ingredients"] = {"ingredients": [], "metadata": {}}

    def _load_health_data(self):
        """加载健康数据"""
        try:
            file_path = os.path.join(self.data_dir, "health_data.json")
            with open(file_path, 'r', encoding='utf-8') as f:
                self._data["health_data"] = json.load(f)
        except Exception as e:
            print(f"加载健康数据失败: {e}")
            self._data["health_data"] = {
                "metadata": {},
                "chronic_diseases": [],
                "key_nutrition_challenges": []
            }

    def get_ingredients(self) -> Dict[str, Any]:
        """获取所有食材数据"""
        return self._data["ingredients"]

    def get_ingredients_list(self) -> List[Dict[str, Any]]:
        """获取食材列表"""
        return self._data["ingredients"].get("ingredients", [])

    def get_ingredients_by_category(self, category: str) -> List[Dict[str, Any]]:
        """按类别获取食材"""
        ingredients = self.get_ingredients_list()
        return [i for i in ingredients if i.get("category") == category]

    def get_ingredients_by_tag(self, tag: str) -> List[Dict[str, Any]]:
        """按标签获取食材"""
        ingredients = self.get_ingredients_list()
        return [i for i in ingredients if tag in i.get("tags", [])]

    def get_high_risk_ingredients(self) -> List[Dict[str, Any]]:
        """获取高风险食材（腌制品、高脂等）"""
        ingredients = self.get_ingredients_list()
        high_risk_tags = ["高钠", "禁用", "高脂", "限量", "高胆固醇", "心血管病禁忌"]
        return [
            i for i in ingredients
            if any(tag in i.get("tags", []) for tag in high_risk_tags)
        ]

    def get_healthy_ingredients(self) -> List[Dict[str, Any]]:
        """获取健康推荐食材"""
        ingredients = self.get_ingredients_list()
        healthy_tags = ["Omega-3", "低脂", "高钙", "膳食纤维", "MIND饮食", "健脑"]
        return [
            i for i in ingredients
            if any(tag in i.get("tags", []) for tag in healthy_tags)
        ]

    def get_health_data(self) -> Dict[str, Any]:
        """获取所有健康数据"""
        return self._data["health_data"]

    def get_elderly_count(self) -> int:
        """获取老人总数"""
        return self._data["health_data"].get("metadata", {}).get("total_elderly", 0)

    def get_chronic_diseases(self) -> List[Dict[str, Any]]:
        """获取慢性病数据"""
        return self._data["health_data"].get("chronic_diseases", [])

    def get_high_priority_diseases(self) -> List[Dict[str, Any]]:
        """获取高优先级疾病"""
        diseases = self.get_chronic_diseases()
        return [d for d in diseases if d.get("priority", 99) <= 5]

    def get_disease_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取疾病数据"""
        diseases = self.get_chronic_diseases()
        for disease in diseases:
            if disease.get("name") == name or disease.get("name_en") == name:
                return disease
        return None

    def get_nutrition_challenges(self) -> List[Dict[str, Any]]:
        """获取营养挑战"""
        return self._data["health_data"].get("key_nutrition_challenges", [])

    def get_dietary_guidelines(self) -> Dict[str, Any]:
        """获取饮食指南"""
        return self._data["health_data"].get("dietary_guidelines", {})

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        ingredients = self.get_ingredients_list()
        health_data = self.get_health_data()

        return {
            "ingredients_count": len(ingredients),
            "ingredients_categories": len(set(i.get("category") for i in ingredients)),
            "elderly_count": self.get_elderly_count(),
            "diseases_count": len(self.get_chronic_diseases()),
            "high_risk_ingredients": len(self.get_high_risk_ingredients()),
            "healthy_ingredients": len(self.get_healthy_ingredients()),
            "top_diseases": [
                {
                    "name": d.get("name"),
                    "percentage": d.get("percentage"),
                    "count": d.get("count")
                }
                for d in self.get_high_priority_diseases()[:5]
            ]
        }

    def search_ingredients(self, keyword: str) -> List[Dict[str, Any]]:
        """搜索食材"""
        ingredients = self.get_ingredients_list()
        keyword = keyword.lower()
        return [
            i for i in ingredients
            if keyword in i.get("name", "").lower()
            or any(keyword in tag.lower() for tag in i.get("tags", []))
        ]


# 全局数据存储实例
data_store = DataStore()


def get_data_store() -> DataStore:
    """获取数据存储实例"""
    return data_store
