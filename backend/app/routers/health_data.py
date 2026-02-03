"""
健康数据管理API
提供老人健康数据的读取、编辑和保存功能
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/health-data", tags=["健康数据管理"])

DATA_DIR = Path(__file__).parent.parent.parent / "data"
HEALTH_DATA_FILE = DATA_DIR / "health_data.json"


def load_health_data() -> dict:
    """加载健康数据"""
    if not HEALTH_DATA_FILE.exists():
        return {
            "metadata": {
                "report_date": "2026-01",
                "total_elderly": 265,
                "average_age": 82.3,
                "age_range": "29-101"
            },
            "age_distribution": [],
            "chronic_diseases": [],
            "key_nutrition_challenges": [],
            "dietary_guidelines": {}
        }
    try:
        with open(HEALTH_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "metadata": {
                "report_date": "2026-01",
                "total_elderly": 265,
                "average_age": 82.3,
                "age_range": "29-101"
            },
            "age_distribution": [],
            "chronic_diseases": [],
            "key_nutrition_challenges": [],
            "dietary_guidelines": {}
        }


def save_health_data(data: dict) -> None:
    """保存健康数据"""
    with open(HEALTH_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class HealthDataUpdateRequest(BaseModel):
    """健康数据更新请求"""
    metadata: Optional[Dict[str, Any]] = None
    chronic_diseases: Optional[list] = None
    key_nutrition_challenges: Optional[list] = None
    dietary_guidelines: Optional[Dict[str, Any]] = None


class SmartParseRequest(BaseModel):
    """智能解析请求"""
    text: str = Field(..., description="待解析的文本内容")


class ConfirmUpdateRequest(BaseModel):
    """确认更新请求"""
    parsed_data: Dict[str, Any] = Field(..., description="解析后的数据")


@router.get("/")
async def get_health_data() -> dict:
    """
    获取健康数据
    
    返回所有老人健康相关数据，包括：
    - 基本统计信息（人数、年龄分布等）
    - 慢性病数据
    - 营养挑战
    - 膳食指南
    """
    data = load_health_data()
    return {
        "success": True,
        "data": data
    }


@router.get("/summary")
async def get_health_summary() -> dict:
    """
    获取健康数据摘要（用于首页展示）
    """
    data = load_health_data()
    
    # 提取关键摘要信息
    metadata = data.get("metadata", {})
    chronic_diseases = data.get("chronic_diseases", [])
    dietary_guidelines = data.get("dietary_guidelines", {})
    
    # 获取前5个高发慢性病
    top_diseases = sorted(chronic_diseases, key=lambda x: x.get("count", 0), reverse=True)[:5]
    
    # 计算高风险疾病数量
    high_risk_count = len([d for d in chronic_diseases if d.get("risk_level") == "high"])
    
    summary = {
        "total_elderly": metadata.get("total_elderly", 0),
        "average_age": metadata.get("average_age", 0),
        "high_risk_diseases": high_risk_count,
        "top_diseases": [
            {
                "name": d.get("name", ""),
                "count": d.get("count", 0),
                "percentage": d.get("percentage", 0),
                "dietary_requirements": d.get("dietary_requirements", [])[:3]
            }
            for d in top_diseases
        ],
        "dietary_guidelines": {
            "sodium_limit": dietary_guidelines.get("daily_sodium_limit", ""),
            "sugar_limit": dietary_guidelines.get("daily_sugar_limit", ""),
            "protein_target": dietary_guidelines.get("protein_target", ""),
            "calcium_target": dietary_guidelines.get("calcium_target", "")
        }
    }
    
    return {
        "success": True,
        "data": summary
    }


@router.get("/diseases")
async def get_chronic_diseases() -> dict:
    """获取慢性病列表"""
    data = load_health_data()
    diseases = data.get("chronic_diseases", [])
    return {
        "success": True,
        "data": diseases
    }


@router.get("/guidelines")
async def get_dietary_guidelines() -> dict:
    """获取膳食指南"""
    data = load_health_data()
    guidelines = data.get("dietary_guidelines", {})
    return {
        "success": True,
        "data": guidelines
    }


@router.put("/")
async def update_health_data(request: HealthDataUpdateRequest) -> dict:
    """
    更新健康数据
    
    允许更新以下部分：
    - metadata: 基本统计信息
    - chronic_diseases: 慢性病数据
    - key_nutrition_challenges: 营养挑战
    - dietary_guidelines: 膳食指南
    """
    data = load_health_data()
    
    # 更新各部分
    if request.metadata is not None:
        data["metadata"].update(request.metadata)
    
    if request.chronic_diseases is not None:
        data["chronic_diseases"] = request.chronic_diseases
    
    if request.key_nutrition_challenges is not None:
        data["key_nutrition_challenges"] = request.key_nutrition_challenges
    
    if request.dietary_guidelines is not None:
        data["dietary_guidelines"].update(request.dietary_guidelines)
    
    # 保存更新
    save_health_data(data)
    
    return {
        "success": True,
        "message": "健康数据更新成功",
        "data": data
    }


@router.post("/diseases/add")
async def add_chronic_disease(disease: dict) -> dict:
    """添加新的慢性病"""
    data = load_health_data()
    diseases = data.get("chronic_diseases", [])
    
    # 检查是否已存在
    for existing in diseases:
        if existing.get("name") == disease.get("name"):
            return {
                "success": False,
                "message": f"慢性病 '{disease.get('name')}' 已存在"
            }
    
    # 添加新疾病
    diseases.append(disease)
    
    # 重新排序
    diseases.sort(key=lambda x: x.get("count", 0), reverse=True)
    
    data["chronic_diseases"] = diseases
    save_health_data(data)
    
    return {
        "success": True,
        "message": f"慢性病 '{disease.get('name')}' 添加成功",
        "data": disease
    }


@router.delete("/diseases/{disease_name}")
async def delete_chronic_disease(disease_name: str) -> dict:
    """删除慢性病"""
    data = load_health_data()
    diseases = data.get("chronic_diseases", [])
    
    # 查找并删除
    updated_diseases = [d for d in diseases if d.get("name") != disease_name]
    
    if len(updated_diseases) == len(diseases):
        return {
            "success": False,
            "message": f"慢性病 '{disease_name}' 不存在"
        }
    
    data["chronic_diseases"] = updated_diseases
    save_health_data(data)
    
    return {
        "success": True,
        "message": f"慢性病 '{disease_name}' 删除成功"
    }


@router.put("/guidelines")
async def update_dietary_guidelines(guidelines: dict) -> dict:
    """更新膳食指南"""
    data = load_health_data()
    data["dietary_guidelines"].update(guidelines)
    save_health_data(data)
    
    return {
        "success": True,
        "message": "膳食指南更新成功",
        "data": data["dietary_guidelines"]
    }


# ==================== 智能解析功能 ====================

@router.post("/smart-parse")
async def smart_parse_health_data(request: SmartParseRequest) -> dict:
    """
    智能解析健康数据文本
    
    使用LLM解析文本内容，提取并结构化健康数据变更信息，
    返回解析结果供用户确认后再执行更新。
    """
    from ..services.llm_client import LLMClient
    from ..services.data_store import get_data_store
    from ..config import settings
    from ..models import LLMSettings, LLMProvider
    
    try:
        # 获取当前健康数据
        current_data = load_health_data()
        
        # 构建系统提示词
        system_prompt = f"""你是一位专业的养老机构数据管理员，擅长从非结构化的文本中提取和解析健康统计数据。

## 当前健康数据结构
请严格按照以下JSON格式输出解析结果：

```json
{{
  "metadata": {{
    "total_elderly": 总人数（整数）,
    "average_age": 平均年龄（数字，保留1位小数）,
    "age_range": "年龄范围（字符串，如'60-100'）"
  }},
  "chronic_diseases": [
    {{
      "name": "疾病名称（中文）",
      "name_en": "疾病英文名称",
      "count": 患病人数（整数）,
      "percentage": 占比（数字，保留1位小数）,
      "risk_level": "风险等级（high/medium/low）",
      "dietary_requirements": ["饮食要求列表"]
    }}
  ],
  "new_structures": [
    "列出原数据中没有但在文本中提到的新数据结构或新值"
  ],
  "notes": "解析过程中的备注信息"
}}
```

## 重要规则（必须严格遵守）
1. **只返回文本中明确提到的慢性病**：chronic_diseases数组中只能包含文本中明确提到人数的疾病
2. **不要返回原数据中的其他疾病**：即使原数据中有某种疾病，但文本中没提到，也不要包含在chronic_diseases中
3. **更新现有疾病**：如果文本提到的疾病在原数据中存在，更新其人数和占比
4. **新增疾病**：如果文本提到的疾病在原数据中不存在，作为新疾病添加，自动推断合理的risk_level和dietary_requirements
5. **null值处理**：如果无法确定某个字段的值，设为null
6. **new_structures**：必须在"new_structures"字段中列出原数据没有的新内容

## 示例
- 正确：文本提到"高血压：174人"，chronic_diseases只包含高血压
- 错误：把原数据中的糖尿病、脑卒中等也加入chronic_diseases（即使文本没提到）

## 当前原数据（仅供参考，不要直接返回）：
- 总人数: {current_data.get('metadata', {}).get('total_elderly', '未知')}
- 平均年龄: {current_data.get('metadata', {}).get('average_age', '未知')}
- 现有慢性病: {', '.join([d.get('name', '') for d in current_data.get('chronic_diseases', [])])}
"""
        
        user_prompt = f"""请解析以下健康统计数据文本，返回结构化的JSON数据：

{request.text}

请直接输出JSON格式的解析结果，不要添加其他说明文字。"""
        
        # 获取LLM设置
        from ..routers.settings import llm_settings_store
        
        # 查找默认设置或使用系统默认
        llm_config = None
        for setting_id, setting in llm_settings_store.items():
            if setting.get("is_default"):
                llm_config = setting
                break
        
        if llm_config:
            llm_settings = LLMSettings(**llm_config)
        else:
            llm_settings = LLMSettings(
                provider=LLMProvider(settings.DEFAULT_LLM_PROVIDER),
                api_key=settings.DEFAULT_LLM_API_KEY or "",
                model=settings.DEFAULT_LLM_MODEL
            )
        
        # 调用LLM（合并提示词）
        client = LLMClient(llm_settings)
        prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"
        response = await client.chat_completion(prompt)
        content = client.get_response_content(response)
        await client.close()
        
        # 解析JSON响应
        try:
            # 清理markdown代码块
            json_content = content.strip()
            if json_content.startswith("```json"):
                json_content = json_content[7:]
            if json_content.startswith("```"):
                json_content = json_content[3:]
            if json_content.endswith("```"):
                json_content = json_content[:-3]
            json_content = json_content.strip()
            
            parsed_data = json.loads(json_content)

            # 过滤掉没有实际数据的疾病（只保留文本中明确提到的疾病）
            if parsed_data.get("chronic_diseases"):
                valid_diseases = []
                for d in parsed_data["chronic_diseases"]:
                    count = d.get("count")
                    # 只保留有明确人数的疾病
                    # count必须是数字且大于0，不能是null、空字符串、0或其他falsy值
                    if isinstance(count, (int, float)) and count > 0:
                        valid_diseases.append(d)
                parsed_data["chronic_diseases"] = valid_diseases

            return {
                "success": True,
                "message": "解析完成，请确认以下变更",
                "data": {
                    "parsed": parsed_data,
                    "original": current_data,
                    "has_new_structures": len(parsed_data.get("new_structures", [])) > 0
                }
            }
        except json.JSONDecodeError as e:
            # 如果JSON解析失败，返回原始内容供人工处理
            return {
                "success": True,
                "message": "解析完成（请手动确认）",
                "data": {
                    "parsed": None,
                    "raw_response": content,
                    "error": f"JSON解析失败: {str(e)}"
                }
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"智能解析失败: {str(e)}")


@router.post("/smart-parse/confirm")
async def confirm_and_update_health_data(request: ConfirmUpdateRequest) -> dict:
    """
    确认并执行健康数据更新
    
    接收用户确认后的解析结果，执行数据更新。
    """
    try:
        current_data = load_health_data()
        parsed = request.parsed_data
        
        # 更新metadata
        if parsed.get("metadata"):
            metadata = parsed["metadata"]
            if metadata.get("total_elderly") is not None:
                current_data["metadata"]["total_elderly"] = metadata["total_elderly"]
            if metadata.get("average_age") is not None:
                current_data["metadata"]["average_age"] = metadata["average_age"]
            if metadata.get("age_range"):
                current_data["metadata"]["age_range"] = metadata["age_range"]
        
        # 更新慢性病
        if parsed.get("chronic_diseases"):
            new_diseases = parsed["chronic_diseases"]
            existing_diseases = current_data.get("chronic_diseases", [])
            existing_names = {d.get("name") for d in existing_diseases}
            
            for new_d in new_diseases:
                disease_name = new_d.get("name")
                if not disease_name:
                    continue

                # 检查是否已存在
                existing_index = None
                for i, existing in enumerate(existing_diseases):
                    if existing.get("name") == disease_name:
                        existing_index = i
                        break

                if existing_index is not None:
                    # 更新现有疾病 - 只更新非null的字段
                    existing = existing_diseases[existing_index]
                    for key, value in new_d.items():
                        # 只更新非null值，且保留原有值
                        if value is not None:
                            existing[key] = value
                        # 如果是空字符串但原数据有值，保留原值
                        elif value == "" and existing.get(key):
                            pass  # 保留原值，不更新
                else:
                    # 新增疾病
                    # 过滤掉null值，使用默认值填充必要字段
                    cleaned_new_d = {}
                    for key, value in new_d.items():
                        if value is not None:
                            cleaned_new_d[key] = value

                    # 如果没有risk_level，根据患病人数推断
                    if not cleaned_new_d.get("risk_level"):
                        if cleaned_new_d.get("percentage", 0) >= 30:
                            cleaned_new_d["risk_level"] = "high"
                        elif cleaned_new_d.get("percentage", 0) >= 10:
                            cleaned_new_d["risk_level"] = "medium"
                        else:
                            cleaned_new_d["risk_level"] = "low"
                    # 如果没有饮食要求，提供默认值
                    if not cleaned_new_d.get("dietary_requirements"):
                        cleaned_new_d["dietary_requirements"] = ["低盐", "低脂", "均衡饮食"]
                    existing_diseases.append(cleaned_new_d)
            
            # 重新按人数排序
            existing_diseases.sort(key=lambda x: x.get("count", 0), reverse=True)
            current_data["chronic_diseases"] = existing_diseases
        
        # 保存更新
        save_health_data(current_data)
        
        # 生成变更报告
        changes = []
        if parsed.get("new_structures"):
            changes.append(f"新增数据项: {', '.join(parsed['new_structures'])}")
        
        return {
            "success": True,
            "message": "健康数据更新成功",
            "data": {
                "updated_data": current_data,
                "changes": changes
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.get("/smart-parse/template")
async def get_smart_parse_template() -> dict:
    """
    获取智能解析的文本示例
    """
    template = """2026年2月老人健康统计数据更新：

总人数：259人（比上月减少6人）
平均年龄：82.6岁（比上月增加0.3岁）

主要慢性病变化：
1. 高血压：174人（上月177人），占比67.2%
2. 糖尿病：80人（上月83人），占比30.9%
3. 脑卒中：65人，占比25.1%
4. 冠心病：48人，占比18.5%
5. 认知障碍：42人，占比16.2%

新增疾病：
- 痛风：5人，占比1.9%，建议低嘌呤饮食

注意事项：
- 本月新入住3人，出院9人
- 糖尿病患者血糖控制良好比例提升至85%"""
    
    return {
        "success": True,
        "data": {
            "template": template,
            "description": "在此文本框中粘贴或输入包含健康统计数据的文本，系统将自动解析并更新数据库。"
        }
    }
