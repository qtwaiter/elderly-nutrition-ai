"""
设置路由
管理大模型设置和提示词模板
"""
import os
import json
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from ..models import LLMSettings, LLMProvider, WeeklyMenu, MenuItem, AnalysisResult
from ..config import settings

router = APIRouter(prefix="/api/settings", tags=["设置"])

# LLM设置存储文件
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "llm_settings.json")

# 提示词模板存储文件
PROMPT_TEMPLATE_FILE = os.path.join(settings.DATA_DIR, "prompt_templates.json")

# 内存中的设置存储
llm_settings_store = {}
prompt_template_store = {}

# 默认提示词模板
DEFAULT_PROMPT_TEMPLATES = [
    {
        "id": "default_comprehensive",
        "name": "综合营养分析（默认）",
        "description": "完整的营养风险评估，包括高钠、高脂、高糖等全面分析",
        "is_default": True,
        "category": "comprehensive",
        "system_prompt_type": "comprehensive",
        "user_prompt_type": "standard",
        "parameters": {
            "focus_risks": ["高钠", "高脂", "高糖", "膳食纤维不足"],
            "output_format": "full_report"
        }
    },
    {
        "id": "default_hypertension",
        "name": "高血压专项分析",
        "description": "重点关注钠盐摄入和心血管健康相关的营养风险",
        "is_default": False,
        "category": "specialized",
        "system_prompt_type": "hypertension_focus",
        "user_prompt_type": "standard",
        "parameters": {
            "focus_risks": ["高钠", "钾摄入不足", "心血管风险"],
            "output_format": "focused"
        }
    },
    {
        "id": "default_diabetes",
        "name": "糖尿病专项分析",
        "description": "重点关注血糖控制相关的营养风险",
        "is_default": False,
        "category": "specialized",
        "system_prompt_type": "diabetes_focus",
        "user_prompt_type": "standard",
        "parameters": {
            "focus_risks": ["高糖", "碳水化合物", "膳食纤维"],
            "output_format": "focused"
        }
    },
    {
        "id": "default_malnutrition",
        "name": "营养不良风险筛查",
        "description": "重点关注老年人常见的蛋白质和微量元素不足问题",
        "is_default": False,
        "category": "specialized",
        "system_prompt_type": "malnutrition_screening",
        "user_prompt_type": "standard",
        "parameters": {
            "focus_risks": ["蛋白质不足", "维生素缺乏", "能量摄入不足"],
            "output_format": "screening"
        }
    },
    {
        "id": "default_quick",
        "name": "快速评估",
        "description": "简要的营养风险评估，适合日常快速检查",
        "is_default": False,
        "category": "quick",
        "system_prompt_type": "comprehensive",
        "user_prompt_type": "quick",
        "parameters": {
            "focus_risks": ["高钠", "高脂", "高糖"],
            "output_format": "summary"
        }
    }
]

def _load_settings():
    """从文件加载设置"""
    global llm_settings_store, prompt_template_store
    
    # 加载LLM设置
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    llm_settings_store = json.loads(content)
                    print(f"[Settings] 已加载 {len(llm_settings_store)} 个LLM配置")
                else:
                    print(f"[Settings] 配置文件为空文件: {SETTINGS_FILE}")
        else:
            print(f"[Settings] 配置文件不存在: {SETTINGS_FILE}")
    except json.JSONDecodeError as e:
        print(f"[Settings] 配置文件格式错误: {e}")
    except Exception as e:
        print(f"[Settings] 加载配置失败: {e}")
    
    # 加载提示词模板
    try:
        if os.path.exists(PROMPT_TEMPLATE_FILE):
            with open(PROMPT_TEMPLATE_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    prompt_template_store = json.loads(content)
                    print(f"[Settings] 已加载 {len(prompt_template_store)} 个提示词模板")
                else:
                    print(f"[Settings] 提示词模板文件为空")
        else:
            print(f"[Settings] 提示词模板文件不存在: {PROMPT_TEMPLATE_FILE}")
            # 如果文件不存在，使用默认模板
            if not prompt_template_store:
                prompt_template_store = {t["id"]: t for t in DEFAULT_PROMPT_TEMPLATES}
                _save_prompt_templates()
    except json.JSONDecodeError as e:
        print(f"[Settings] 提示词模板文件格式错误: {e}")
    except Exception as e:
        print(f"[Settings] 加载提示词模板失败: {e}")

def _save_settings():
    """保存设置到文件"""
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(llm_settings_store, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Settings] 保存配置失败: {e}")

def _save_prompt_templates():
    """保存提示词模板到文件"""
    try:
        os.makedirs(os.path.dirname(PROMPT_TEMPLATE_FILE), exist_ok=True)
        with open(PROMPT_TEMPLATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(prompt_template_store, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Settings] 保存提示词模板失败: {e}")

# 启动时加载设置
print(f"[Settings] 配置文件路径: {SETTINGS_FILE}")
_load_settings()
print(f"[Settings] 加载后配置数量: {len(llm_settings_store)}")


class LLMSettingsRequest(BaseModel):
    """LLM设置请求"""
    provider: str = Field(..., description="提供商")
    api_key: str = Field(..., description="API密钥")
    model: str = Field(..., description="模型名称")
    base_url: Optional[str] = Field(default=None, description="自定义基础URL")
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4000, ge=100, le=8000)
    is_default: bool = Field(default=False)


@router.get("/llm/providers")
async def get_llm_providers():
    """获取内置大模型提供商列表"""
    providers = []
    for key, config in settings.BUILTIN_PROVIDERS.items():
        providers.append({
            "id": key,
            "name": config["name"],
            "models": config["models"],
            "default_model": config["default_model"],
            "base_url": config["base_url"]
        })

    return {
        "success": True,
        "data": providers
    }


@router.get("/llm")
async def get_llm_settings():
    """获取所有LLM设置"""
    settings_list = []
    for setting_id, setting in llm_settings_store.items():
        # 隐藏API密钥
        setting_copy = setting.copy()
        if setting_copy.get("api_key"):
            setting_copy["api_key"] = "*" * 8 + setting_copy["api_key"][-4:]
        settings_list.append({
            "id": setting_id,
            **setting_copy
        })

    return {
        "success": True,
        "data": settings_list
    }


@router.get("/llm/default")
async def get_default_llm_setting():
    """获取默认LLM设置"""
    # 查找默认设置
    for setting_id, setting in llm_settings_store.items():
        if setting.get("is_default"):
            setting_copy = setting.copy()
            if setting_copy.get("api_key"):
                setting_copy["api_key"] = "*" * 8 + setting_copy["api_key"][-4:]
            return {
                "success": True,
                "data": {"id": setting_id, **setting_copy}
            }

    # 如果没有设置默认，返回系统默认
    return {
        "success": True,
        "data": {
            "provider": settings.DEFAULT_LLM_PROVIDER,
            "model": settings.DEFAULT_LLM_MODEL,
            "is_system_default": True
        }
    }


@router.post("/llm")
async def create_llm_setting(request: LLMSettingsRequest):
    """创建LLM设置"""
    import uuid

    setting_id = str(uuid.uuid4())

    # 验证提供商
    if request.provider not in settings.BUILTIN_PROVIDERS:
        raise HTTPException(status_code=400, detail=f"不支持的提供商: {request.provider}")

    # 如果是自定义提供商，必须提供base_url
    if request.provider == "custom" and not request.base_url:
        raise HTTPException(status_code=400, detail="自定义提供商必须提供base_url")

    # 如果设置为默认，取消其他默认设置
    if request.is_default:
        for sid, s in llm_settings_store.items():
            s["is_default"] = False

    setting_data = {
        "provider": request.provider,
        "api_key": request.api_key,
        "model": request.model,
        "base_url": request.base_url,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
        "is_default": request.is_default
    }

    llm_settings_store[setting_id] = setting_data
    
    # 保存到文件
    _save_settings()

    # 隐藏API密钥返回
    setting_copy = setting_data.copy()
    setting_copy["api_key"] = "*" * 8 + setting_copy["api_key"][-4:]

    return {
        "success": True,
        "message": "设置创建成功",
        "data": {"id": setting_id, **setting_copy}
    }


@router.put("/llm/{setting_id}")
async def update_llm_setting(setting_id: str, request: LLMSettingsRequest):
    """更新LLM设置"""
    if setting_id not in llm_settings_store:
        raise HTTPException(status_code=404, detail="设置不存在")

    # 如果设置为默认，取消其他默认设置
    if request.is_default:
        for sid, s in llm_settings_store.items():
            if sid != setting_id:
                s["is_default"] = False

    setting_data = {
        "provider": request.provider,
        "api_key": request.api_key,
        "model": request.model,
        "base_url": request.base_url,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
        "is_default": request.is_default
    }

    llm_settings_store[setting_id] = setting_data
    
    # 保存到文件
    _save_settings()

    # 隐藏API密钥返回
    setting_copy = setting_data.copy()
    setting_copy["api_key"] = "*" * 8 + setting_copy["api_key"][-4:]

    return {
        "success": True,
        "message": "设置更新成功",
        "data": {"id": setting_id, **setting_copy}
    }


@router.delete("/llm/{setting_id}")
async def delete_llm_setting(setting_id: str):
    """删除LLM设置"""
    if setting_id not in llm_settings_store:
        raise HTTPException(status_code=404, detail="设置不存在")

    del llm_settings_store[setting_id]
    
    # 保存到文件
    _save_settings()

    return {
        "success": True,
        "message": "设置删除成功"
    }


@router.post("/llm/{setting_id}/test")
async def test_llm_setting(setting_id: str):
    """测试LLM设置"""
    print(f"[Test] 收到测试请求, setting_id: {setting_id}")
    print(f"[Test] 当前存储的keys: {list(llm_settings_store.keys())}")
    if setting_id not in llm_settings_store:
        raise HTTPException(status_code=404, detail=f"设置不存在: {setting_id}")

    setting = llm_settings_store[setting_id]

    try:
        from ..services.llm_client import LLMClient
        from ..models import LLMSettings

        llm_settings = LLMSettings(**setting)
        client = LLMClient(llm_settings)

        # 简单的测试调用
        response = await client.chat_completion(
            prompt="你是一个助手，请简短回复。\n\n用户：你好"
        )

        content = client.get_response_content(response)

        await client.close()

        return {
            "success": True,
            "message": "连接测试成功",
            "data": {
                "response": content[:100]  # 只返回前100字符
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"连接测试失败: {str(e)}")


@router.get("/system")
async def get_system_settings():
    """获取系统设置"""
    return {
        "success": True,
        "data": {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "max_upload_size": settings.MAX_UPLOAD_SIZE,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE / 1024 / 1024,
            "allowed_extensions": settings.ALLOWED_EXTENSIONS
        }
    }


# ==================== 提示词模板管理 API ====================

class PromptTemplateRequest(BaseModel):
    """提示词模板请求"""
    name: str = Field(..., description="模板名称", min_length=1, max_length=100)
    description: str = Field(default="", description="模板描述")
    category: str = Field(default="custom", description="分类")
    system_prompt: str = Field(..., description="提示词内容", min_length=10)
    user_prompt_template: str = Field(default="{menu_content}", description="用户提示词模板（已废弃，保留兼容性）")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="其他参数")
    is_default: bool = Field(default=False, description="是否设为默认")


class PromptTemplateResponse(BaseModel):
    """提示词模板响应"""
    id: str
    name: str
    description: str
    category: str
    system_prompt_type: Optional[str] = None
    user_prompt_type: Optional[str] = None
    system_prompt: Optional[str] = None
    user_prompt_template: Optional[str] = None
    parameters: Dict[str, Any]
    is_default: bool
    is_custom: bool = True


@router.get("/prompts")
async def get_prompt_templates(category: Optional[str] = None):
    """
    获取所有提示词模板
    
    Args:
        category: 可选，按分类筛选
    """
    templates = []
    for template_id, template in prompt_template_store.items():
        if category and template.get("category") != category:
            continue
        
        # 区分系统模板和自定义模板
        is_custom = not template_id.startswith("default_")
        
        response_data = {
            "id": template_id,
            "name": template.get("name", template_id),
            "description": template.get("description", ""),
            "category": template.get("category", "custom"),
            "system_prompt_type": template.get("system_prompt_type"),
            "user_prompt_type": template.get("user_prompt_type"),
            "system_prompt": template.get("system_prompt") if is_custom else None,
            "user_prompt_template": template.get("user_prompt_template") if is_custom else None,
            "parameters": template.get("parameters", {}),
            "is_default": template.get("is_default", False),
            "is_custom": is_custom
        }
        templates.append(response_data)
    
    # 按分类和是否为默认排序
    templates.sort(key=lambda x: (0 if x["is_default"] else 1, x["category"], x["name"]))
    
    return {
        "success": True,
        "data": templates
    }


@router.get("/prompts/categories")
async def get_prompt_categories():
    """获取提示词模板分类列表"""
    categories = set()
    for template in prompt_template_store.values():
        if template.get("category"):
            categories.add(template["category"])
    
    return {
        "success": True,
        "data": sorted(list(categories))
    }


@router.get("/prompts/{template_id}")
async def get_prompt_template(template_id: str):
    """获取单个提示词模板"""
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    template = prompt_template_store[template_id]
    is_custom = not template_id.startswith("default_")
    
    return {
        "success": True,
        "data": {
            "id": template_id,
            "name": template.get("name", template_id),
            "description": template.get("description", ""),
            "category": template.get("category", "custom"),
            "system_prompt_type": template.get("system_prompt_type"),
            "user_prompt_type": template.get("user_prompt_type"),
            "system_prompt": template.get("system_prompt") if is_custom else None,
            "user_prompt_template": template.get("user_prompt_template") if is_custom else None,
            "parameters": template.get("parameters", {}),
            "is_default": template.get("is_default", False),
            "is_custom": is_custom
        }
    }


@router.post("/prompts")
async def create_prompt_template(request: PromptTemplateRequest):
    """
    创建提示词模板
    
    只能创建自定义模板，系统模板由系统内置
    """
    import uuid
    
    template_id = str(uuid.uuid4())
    
    # 如果设置为默认，取消其他默认设置
    if request.is_default:
        for tid, t in prompt_template_store.items():
            t["is_default"] = False
    
    template_data = {
        "name": request.name,
        "description": request.description,
        "category": request.category,
        "system_prompt": request.system_prompt,
        "user_prompt_template": request.user_prompt_template,
        "parameters": request.parameters,
        "is_default": request.is_default,
        "is_custom": True
    }
    
    prompt_template_store[template_id] = template_data
    
    # 保存到文件
    _save_prompt_templates()
    
    return {
        "success": True,
        "message": "提示词模板创建成功",
        "data": {
            "id": template_id,
            **template_data,
            "system_prompt": None,  # 创建后不返回完整内容
            "user_prompt_template": None
        }
    }


@router.put("/prompts/{template_id}")
async def update_prompt_template(template_id: str, request: PromptTemplateRequest):
    """
    更新提示词模板
    
    只能更新自定义模板，不能更新系统内置模板
    """
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    if template_id.startswith("default_"):
        raise HTTPException(status_code=403, detail="系统内置模板不能修改")
    
    # 如果设置为默认，取消其他默认设置
    if request.is_default:
        for tid, t in prompt_template_store.items():
            if tid != template_id:
                t["is_default"] = False
    
    template_data = {
        "name": request.name,
        "description": request.description,
        "category": request.category,
        "system_prompt": request.system_prompt,
        "user_prompt_template": request.user_prompt_template,
        "parameters": request.parameters,
        "is_default": request.is_default,
        "is_custom": True
    }
    
    prompt_template_store[template_id] = template_data
    
    # 保存到文件
    _save_prompt_templates()
    
    return {
        "success": True,
        "message": "提示词模板更新成功",
        "data": {
            "id": template_id,
            **template_data,
            "system_prompt": None,
            "user_prompt_template": None
        }
    }


@router.delete("/prompts/{template_id}")
async def delete_prompt_template(template_id: str):
    """
    删除提示词模板
    
    只能删除自定义模板，不能删除系统内置模板
    """
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    if template_id.startswith("default_"):
        raise HTTPException(status_code=403, detail="系统内置模板不能删除")
    
    del prompt_template_store[template_id]
    
    # 保存到文件
    _save_prompt_templates()
    
    return {
        "success": True,
        "message": "提示词模板删除成功"
    }


@router.post("/prompts/{template_id}/set-default")
async def set_default_prompt_template(template_id: str):
    """
    设置默认提示词模板
    """
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    # 取消所有模板的默认设置
    for tid, t in prompt_template_store.items():
        t["is_default"] = False
    
    # 设置新的默认模板
    prompt_template_store[template_id]["is_default"] = True
    
    # 保存到文件
    _save_prompt_templates()
    
    return {
        "success": True,
        "message": "已设为默认模板"
    }


@router.post("/prompts/{template_id}/duplicate")
async def duplicate_prompt_template(template_id: str):
    """
    复制提示词模板
    """
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    import uuid
    
    original = prompt_template_store[template_id]
    new_id = str(uuid.uuid4())
    
    # 创建副本
    new_template = original.copy()
    new_template["name"] = f"{original.get('name', '复制')} - 副本"
    new_template["is_default"] = False
    new_template["is_custom"] = True
    
    prompt_template_store[new_id] = new_template
    
    # 保存到文件
    _save_prompt_templates()
    
    return {
        "success": True,
        "message": "模板复制成功",
        "data": {
            "id": new_id,
            "name": new_template["name"]
        }
    }


@router.get("/prompts/{template_id}/preview")
async def preview_prompt_template(template_id: str, menu_content: str = Query(...)):
    """
    预览提示词模板生成的完整提示词（合并后的单提示词）

    Args:
        template_id: 模板ID
        menu_content: 菜谱内容
    """
    if template_id not in prompt_template_store:
        raise HTTPException(status_code=404, detail="模板不存在")

    template = prompt_template_store[template_id]

    # 获取数据存储实例
    from ..services.data_store import get_data_store
    data_store = get_data_store()

    # 构建预览提示词
    from ..services.llm_client import NutritionAnalysisPromptBuilder

    # 获取统计数据
    stats = data_store.get_statistics()
    ingredients_sample = data_store.get_ingredients_list()[:20]
    high_priority_diseases = data_store.get_high_priority_diseases()
    challenges = data_store.get_nutrition_challenges()

    ingredients_list = "\n".join([
        f"- {i['name']} ({', '.join(i.get('tags', [])[:3])})"
        for i in ingredients_sample
    ])

    diseases_info = "\n".join([
        f"- {d['name']}: {d['percentage']}% ({d['count']}人) - {', '.join(d.get('dietary_requirements', [])[:2])}"
        for d in high_priority_diseases[:5]
    ])

    challenges_text = "\n".join([
        f"- {c['challenge']}: 影响{c['affected_population']}，{c['requirement']}"
        for c in challenges[:5]
    ])

    # 构建合并后的提示词
    if template.get("system_prompt"):
        prompt = template["system_prompt"]
        # 替换所有占位符
        prompt = prompt.replace("{elderly_count}", str(stats['elderly_count']))
        prompt = prompt.replace("{ingredients_count}", str(stats['ingredients_count']))
        prompt = prompt.replace("{ingredients_list}", ingredients_list)
        prompt = prompt.replace("{diseases_info}", diseases_info)
        prompt = prompt.replace("{challenges}", challenges_text)
        prompt = prompt.replace("{menu_content}", menu_content)
    else:
        # 使用默认提示词
        system_prompt = NutritionAnalysisPromptBuilder.build_system_prompt(data_store)
        user_prompt = f"""请对以下周菜谱进行营养风险评估：

## 本周菜谱（原始文本）
{menu_content}

## 关键营养挑战
{challenges_text}

请基于上述信息，生成完整的营养风险评估报告。
注意：菜谱文本可能格式不规整，请根据内容自行理解分析。"""
        prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

    return {
        "success": True,
        "data": {
            "system_prompt": prompt
        }
    }
