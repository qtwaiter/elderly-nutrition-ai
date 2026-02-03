"""
智能菜品建议API
根据食材生成菜品建议，支持AI辅助生成新菜品
"""
import json
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from fastapi import APIRouter

router = APIRouter(prefix="/api/dishes", tags=["智能菜品建议"])

DATA_DIR = Path(__file__).parent.parent.parent / "data"
DISHES_FILE = DATA_DIR / "dishes.json"


def load_dishes_data() -> dict:
    """加载菜品数据"""
    if not DISHES_FILE.exists():
        return {"categories": [], "tags": [], "dishes": []}
    try:
        with open(DISHES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"categories": [], "tags": [], "dishes": []}


def save_dishes_data(data: dict) -> None:
    """保存菜品数据"""
    with open(DISHES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# 菜品分类和标签（用于生成新菜品）
CATEGORIES = {
    "main": "主食类",
    "soup": "汤品类",
    "vegetable": "素菜类",
    "half_meat": "半荤类",
    "meat": "荤菜类",
    "set_meal": "员工餐套餐"
}

TAGS = {
    "recommended": "推荐",
    "moderate": "适量",
    "limited": "限制",
    "not_recommended": "不建议"
}


class IngredientSuggestRequest(BaseModel):
    """食材建议请求"""
    ingredients: List[str]
    category: Optional[str] = None
    max_results: int = 5


class TextAnalyzeRequest(BaseModel):
    """文本分析请求"""
    text: str
    max_suggestions: int = 5


class GenerateDishRequest(BaseModel):
    """生成新菜品请求"""
    ingredients: List[str]
    requirements: str = ""
    category: str = "main"


class DishSaveRequest(BaseModel):
    """保存菜品请求"""
    name: str
    category: str
    tags: List[str]
    description: str


@router.post("/suggest/by-ingredients")
async def suggest_by_ingredients(request: IngredientSuggestRequest) -> dict:
    """
    根据食材从菜品库中智能匹配现有菜品
    
    先调用AI大模型解析食材语义，然后智能匹配菜品库
    例如："三黄鸡" → "鸡肉" → 匹配所有含鸡肉的菜品
    
    Args:
        ingredients: 食材列表
        category: 菜品分类筛选
        max_results: 最大返回数量
    """
    ingredient_list = [i.strip() for i in request.ingredients if i.strip()]
    
    if not ingredient_list:
        return {
            "success": False,
            "error": "请提供食材列表",
            "data": None
        }
    
    # 调用AI解析食材语义
    ingredient_analysis = await analyze_ingredients_ai(ingredient_list)
    
    # 加载菜品数据
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = {cat["id"]: cat["name"] for cat in data.get("categories", [])}
    
    # 智能匹配菜品
    matched_dishes = []
    for dish in dishes:
        # 按分类筛选
        if request.category and dish["category"] != request.category:
            continue
        
        dish_name = dish["name"].lower()
        dish_desc = dish.get("description", "").lower()
        
        # 计算匹配分数
        match_info = calculate_match_score(dish_name, dish_desc, ingredient_list, ingredient_analysis)
        
        if match_info["score"] > 0:
            matched_dishes.append({
                "name": dish["name"],
                "category": dish["category"],
                "category_name": categories.get(dish["category"], dish["category"]),
                "tags": dish.get("tags", []),
                "description": dish.get("description", ""),
                "match_score": match_info["score"],
                "matched_ingredients": match_info["matched_ingredients"],
                "match_type": match_info["match_type"]  # direct 或 semantic
            })
    
    # 按匹配度排序
    matched_dishes.sort(key=lambda x: (x["match_score"], len(x.get("matched_ingredients", []))), reverse=True)
    
    # 获取标签统计
    tag_stats = {"recommended": 0, "moderate": 0, "limited": 0, "not_recommended": 0}
    for dish in matched_dishes:
        for tag in dish.get("tags", []):
            if tag in tag_stats:
                tag_stats[tag] += 1
    
    return {
        "success": True,
        "data": {
            "matched_dishes": matched_dishes[:request.max_results],
            "total_found": len(matched_dishes),
            "ingredient_count": len(ingredient_list),
            "ingredient_analysis": ingredient_analysis,  # AI解析结果
            "tag_stats": tag_stats,
            "need_ai_generation": len(matched_dishes) == 0
        }
    }


async def analyze_ingredients_ai(ingredients: List[str]) -> dict:
    """
    调用AI大模型分析食材，返回语义类别
    
    例如：
    - 输入：["本地精品茄子", "三黄鸡"]
    - 输出：{"本地精品茄子": ["茄子", "蔬菜"], "三黄鸡": ["鸡肉", "禽类"]}
    
    重点：提取食材的核心名称，忽略前缀描述（如"本地"、"精品"、"新鲜"等）
    """
    # 加载食材库用于参考
    DATA_FILE = DATA_DIR / "ingredients.json"
    ingredient_categories = {}
    all_ingredients = []
    
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                ing_data = json.load(f)
                # 构建食材到类别的映射
                for cat in ing_data.get("categories", []):
                    for ing in cat.get("items", []):
                        ing_name = ing["name"].lower()
                        ingredient_categories[ing_name] = cat["name"]
                        all_ingredients.append(ing_name)
        except Exception:
            pass
    
    # 构建食材库参考列表（按类别组织）
    category_refs = []
    for ing_name, cat_name in ingredient_categories.items():
        category_refs.append(f"{ing_name} → {cat_name}")
    
    prompt = f"""你是一个养老食堂食材分析专家。请从输入的食材名称中提取核心食材类别。

输入食材：{', '.join(ingredients)}

食材库参考：
{', '.join(category_refs[:50])}

要求：
1. 从输入中提取核心食材名称，忽略前缀描述词（如"本地"、"精品"、"新鲜"、"有机"、"散养"等）
2. 将核心食材映射到最合适的类别
3. 特殊规则：
   - "本地精品茄子" → ["茄子", "蔬菜"]
   - "三黄鸡" → ["鸡肉", "禽类"]
   - "新鲜青菜" → ["青菜", "蔬菜"]
   - "有机胡萝卜" → ["胡萝卜", "蔬菜"]

请返回JSON格式（只返回输入食材的分析结果）：
{{
  "本地精品茄子": ["茄子", "蔬菜"],
  "三黄鸡": ["鸡肉", "禽类"]
}}

重要：只返回JSON字符串，不要有```json代码块，不要有其他内容。"""
    
    try:
        # 加载用户保存的LLM配置
        from ..config import settings as app_settings
        import os
        import json as json_module
        
        SETTINGS_FILE = os.path.join(app_settings.DATA_DIR, "llm_settings.json")
        llm_settings_store = {}
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if content.strip():
                        llm_settings_store = json_module.loads(content)
            except Exception:
                pass
        
        # 获取配置
        api_key = ""
        provider = app_settings.DEFAULT_LLM_PROVIDER
        model = app_settings.DEFAULT_LLM_MODEL
        base_url = app_settings.DEFAULT_LLM_BASE_URL
        
        for setting_id, setting in llm_settings_store.items():
            if setting.get("is_default"):
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
                break
            elif not api_key:
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
        
        if not api_key:
            # 没有配置时返回空，使用直接匹配
            return {ing: [ing] for ing in ingredients}
        
        # 调用LLM
        from ..services.llm_client import LLMClient
        from ..models import LLMSettings, LLMProvider
        
        llm_settings = LLMSettings(
            provider=LLMProvider(provider),
            api_key=api_key,
            model=model,
            base_url=base_url
        )
        
        llm_client = LLMClient(llm_settings)
        response = await llm_client.chat_completion("", prompt)
        response_text = llm_client.get_response_content(response)
        await llm_client.close()
        
        # 清理并解析JSON
        response_text = response_text.strip()
        if response_text.startswith("```"):
            response_text = re.sub(r'^```[a-z]*\n', '', response_text)
            response_text = re.sub(r'\n```$', '', response_text)
        
        analysis_result = json.loads(response_text)
        
        # 确保每个食材都有类别
        for ing in ingredients:
            if ing not in analysis_result:
                analysis_result[ing] = [ing]
        
        return analysis_result
        
    except Exception as e:
        print(f"AI分析食材失败: {e}")
        # 失败时返回原食材作为类别
        return {ing: [ing] for ing in ingredients}


def calculate_match_score(dish_name: str, dish_desc: str, ingredients: List[str], ingredient_analysis: dict) -> dict:
    """
    计算菜品与食材的匹配度
    
    优先使用AI分析的语义类别进行匹配
    """
    matched_ingredients = []
    match_type = "none"
    
    # 1. 首先检查直接匹配（食材名直接出现在菜品名或描述中）
    direct_matches = set()
    for ing in ingredients:
        ing_lower = ing.lower()
        if ing_lower in dish_name or ing_lower in dish_desc:
            direct_matches.add(ing)
    
    # 2. 使用AI分析的语义类别进行匹配
    semantic_matches = set()
    category_keywords = []
    
    for ing, categories in ingredient_analysis.items():
        category_keywords.extend([c.lower() for c in categories])
    
    # 检查类别关键词是否匹配菜品
    for keyword in category_keywords:
        if keyword in dish_name or keyword in dish_desc:
            # 找到对应的原食材
            for ing, categories in ingredient_analysis.items():
                if keyword in [c.lower() for c in categories] and ing not in direct_matches:
                    semantic_matches.add(ing)
                    break
    
    # 合并匹配结果
    all_matched = direct_matches.union(semantic_matches)
    
    if direct_matches:
        match_type = "direct"
    elif semantic_matches:
        match_type = "semantic"
    
    # 计算分数
    if len(ingredients) > 0:
        # 直接匹配权重更高
        score = (len(direct_matches) * 1.0 + len(semantic_matches) * 0.7) / len(ingredients)
    else:
        score = 0
    
    return {
        "score": score,
        "matched_ingredients": list(all_matched),
        "match_type": match_type
    }


@router.post("/analyze-text")
async def analyze_text(request: TextAnalyzeRequest) -> dict:
    """
    调用AI大模型分析用户文本需求，智能推荐菜品
    
    Args:
        text: 用户需求描述（如"今天想吃清淡的汤，适合高血压老人"）
        max_suggestions: 最大建议数量
    """
    # 加载数据
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = {cat["id"]: cat["name"] for cat in data.get("categories", [])}
    
    # 构建菜品库摘要（用于AI分析）
    dish_summary = []
    for dish in dishes[:50]:  # 限制数量
        dish_summary.append({
            "name": dish["name"],
            "category": dish["category"],
            "category_name": categories.get(dish["category"], dish["category"]),
            "tags": dish.get("tags", []),
            "description": dish.get("description", "")[:100]
        })
    
    # 构建提示词
    prompt = f"""你是一个养老食堂菜品推荐专家。请分析用户需求并从菜品库中推荐合适的菜品。

用户需求：{request.text}

菜品库（部分）：
{json.dumps(dish_summary, ensure_ascii=False, indent=2)}

请分析用户需求并返回JSON格式：
{{
  "analysis": "用户需求的简要分析",
  "category_preference": "偏好的菜品分类（如soup/汤品, vegetable/素菜, meat/荤菜等）",
  "health_notes": "健康相关注意事项（如低钠、低脂、软烂等）",
  "tag_preference": ["推荐", "适量"],  // 基于需求分析的标签
  "required_keywords": ["汤", "清淡"],  // 必须匹配的关键词
  "excluded_keywords": ["油炸", "辛辣"],  // 需要排除的关键词
  "suggestions": ["菜品名称1", "菜品名称2", "菜品名称3"]  // 从菜品库中推荐的菜品名称
}}

要求：
1. 仔细分析用户描述中的健康需求（高血压、糖尿病等）
2. 从菜品库中选择最匹配的菜品
3. 标签：recommended=推荐, moderate=适量, limited=限制, not_recommended=不建议
4. 只返回JSON字符串，不要有其他内容
"""
    
    try:
        # 调用AI
        from ..services.llm_client import LLMClient
        from ..models import LLMSettings, LLMProvider
        from ..config import settings as app_settings
        import os
        
        # 加载用户配置
        SETTINGS_FILE = os.path.join(app_settings.DATA_DIR, "llm_settings.json")
        llm_settings_store = {}
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if content.strip():
                        llm_settings_store = json.loads(content)
            except Exception:
                pass
        
        api_key = ""
        provider = app_settings.DEFAULT_LLM_PROVIDER
        model = app_settings.DEFAULT_LLM_MODEL
        base_url = app_settings.DEFAULT_LLM_BASE_URL
        
        for setting_id, setting in llm_settings_store.items():
            if setting.get("is_default"):
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
                break
            elif not api_key:
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
        
        # 如果没有配置，使用简单规则匹配
        if not api_key:
            return await simple_text_analysis(request, data, categories)
        
        # 调用AI
        llm_settings = LLMSettings(
            provider=LLMProvider(provider),
            api_key=api_key,
            model=model,
            base_url=base_url
        )
        
        llm_client = LLMClient(llm_settings)
        response = await llm_client.chat_completion("", prompt)
        response_text = llm_client.get_response_content(response)
        await llm_client.close()
        
        # 清理并解析JSON
        response_text = response_text.strip()
        if response_text.startswith("```"):
            response_text = re.sub(r'^```[a-z]*\n', '', response_text)
            response_text = re.sub(r'\n```$', '', response_text)
        
        ai_analysis = json.loads(response_text)
        
        # 从菜品库中匹配
        suggestions = []
        required_keywords = [k.lower() for k in ai_analysis.get("required_keywords", [])]
        excluded_keywords = [k.lower() for k in ai_analysis.get("excluded_keywords", [])]
        tag_preference = ai_analysis.get("tag_preference", ["推荐", "适量"])
        suggested_names = [n.lower() for n in ai_analysis.get("suggestions", [])]
        
        for dish in dishes:
            dish_name = dish["name"].lower()
            dish_desc = dish.get("description", "").lower()
            dish_tags = dish.get("tags", [])
            
            # 排除不合适的
            if excluded_keywords:
                if any(kw in dish_name or kw in dish_desc for kw in excluded_keywords):
                    continue
            
            # 计算匹配分数
            score = 0
            matched_reasons = []
            
            # 1. AI直接推荐的菜品
            if any(sn in dish_name or dish_name in sn for sn in suggested_names):
                score += 10
                matched_reasons.append("AI推荐")
            
            # 2. 标签匹配
            tag_map = {"推荐": "recommended", "适量": "moderate", "限制": "limited", "不建议": "not_recommended"}
            for pref_tag in tag_preference:
                if tag_map.get(pref_tag) in dish_tags:
                    score += 3
                    matched_reasons.append("标签匹配")
                    break
            
            # 3. 关键词匹配
            for kw in required_keywords:
                if kw in dish_name or kw in dish_desc:
                    score += 2
                    matched_reasons.append(f"关键词'{kw}'")
            
            # 4. 分类匹配
            category_preference = ai_analysis.get("category_preference", "")
            if category_preference:
                cat_map = {"汤品": "soup", "主食": "main", "素菜": "vegetable", "荤菜": "meat", "半荤": "half_meat"}
                if category_preference.lower() in cat_map:
                    if dish["category"] == cat_map[category_preference.lower()]:
                        score += 2
                        matched_reasons.append("分类匹配")
            
            if score > 0:
                suggestions.append({
                    "name": dish["name"],
                    "category": dish["category"],
                    "category_name": categories.get(dish["category"], dish["category"]),
                    "tags": dish_tags,
                    "description": dish.get("description", ""),
                    "relevance_score": score,
                    "ai_analysis": ai_analysis.get("analysis", "")
                })
        
        # 按相关性排序
        suggestions.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return {
            "success": True,
            "data": {
                "input_text": request.text,
                "ai_analysis": ai_analysis.get("analysis", ""),
                "suggestions": suggestions[:request.max_suggestions],
                "total_found": len(suggestions),
                "need_ai_suggestion": len(suggestions) < request.max_suggestions,
                "health_notes": ai_analysis.get("health_notes", "")
            }
        }
        
    except Exception as e:
        print(f"AI分析文本失败: {e}")
        # 失败时使用简单规则匹配
        return await simple_text_analysis(request, data, categories)


async def simple_text_analysis(request: TextAnalyzeRequest, data: dict, categories: dict) -> dict:
    """简单文本分析（当AI不可用时）"""
    text_lower = request.text.lower()
    
    # 需求分类
    category_keywords = {
        "soup": ["汤", "汤类", "炖", "煮"],
        "main": ["饭", "粥", "面", "主食", "米饭"],
        "vegetable": ["蔬菜", "素", "青菜", "绿色"],
        "meat": ["肉", "鸡", "鱼", "荤", "红烧"],
        "half_meat": ["蛋", "炒"],
    }
    
    # 标签关键词
    tag_keywords = {
        "recommended": ["清淡", "健康", "适合", "推荐", "软烂", "易消化", "高血压", "糖尿病"],
        "moderate": ["适量", "偶尔", "普通"],
        "limited": ["高油", "高盐", "控制", "少油"],
        "not_recommended": ["油炸", "辛辣", "刺激"]
    }
    
    # 匹配标签
    matched_tags = []
    for tag, keywords in tag_keywords.items():
        for kw in keywords:
            if kw in text_lower:
                matched_tags.append(tag)
                break
    
    if not matched_tags:
        matched_tags = ["recommended", "moderate"]
    
    # 匹配菜品
    suggestions = []
    for dish in data.get("dishes", []):
        dish_tags = dish.get("tags", [])
        if not any(tag in matched_tags for tag in dish_tags):
            continue
        
        score = 0
        dish_name = dish["name"].lower()
        dish_desc = dish.get("description", "").lower()
        
        for kw in category_keywords.values():
            for word in kw:
                if word in dish_name or word in dish_desc:
                    score += 1
        
        if score > 0 or not matched_tags:
            suggestions.append({
                "name": dish["name"],
                "category": dish["category"],
                "category_name": categories.get(dish["category"], dish["category"]),
                "tags": dish_tags,
                "description": dish.get("description", ""),
                "relevance_score": score,
                "ai_analysis": "基于关键词匹配"
            })
    
    suggestions.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    return {
        "success": True,
        "data": {
            "input_text": request.text,
            "ai_analysis": "基于简单关键词分析",
            "suggestions": suggestions[:request.max_suggestions],
            "total_found": len(suggestions),
            "need_ai_suggestion": len(suggestions) < request.max_suggestions,
            "health_notes": ""
        }
    }


@router.post("/generate")
async def generate_dish(request: GenerateDishRequest) -> dict:
    """
    调用AI大模型生成3道新菜品建议
    
    Args:
        ingredients: 可用食材列表
        requirements: 特殊要求（如"适合高血压老人"）
        category: 菜品分类
    """
    # 加载数据用于参考
    data = load_dishes_data()
    categories_list = data.get("categories", [])
    
    # 构建参考示例
    category_examples = []
    for cat in categories_list[:3]:
        cat_dishes = [d for d in data.get("dishes", []) if d["category"] == cat["id"]][:3]
        for d in cat_dishes:
            category_examples.append({
                "name": d["name"],
                "category": cat["name"],
                "tags": d.get("tags", []),
                "description": d.get("description", "")
            })
    
    # 构建提示词 - 一次性生成3个菜品
    category_name = CATEGORIES.get(request.category, "主食类")
    
    prompt = f"""你是一个养老食堂菜品规划专家。请根据以下信息一次性生成3道不同的适合老年人的菜品建议。

【重要提示】
- 养老机构采用"四菜一汤"供餐模式，主食（米饭、粥、面条等）是独立供应的
- 请生成独立的菜品（如炒菜、炖菜、汤品等），不要生成与主食混合的菜品
- 不要生成：炒饭、粥类、烩饭、泡饭、面条类、粉类等含主食的菜品
- 优先生成：清炒类、红烧类、蒸菜类、炖汤类、凉拌类等独立菜品

可用食材：{', '.join(request.ingredients)}
菜品分类：{category_name}
特殊要求：{request.requirements if request.requirements else '适合老年人日常食用，软烂易消化，低钠低脂'}

请生成3道不同的独立菜品，必须都使用提供的食材（每道菜可以使用部分或全部食材）。

参考格式（请严格按照此格式返回JSON数组）：
[
  {{
    "name": "菜品名称1",
    "category": "{request.category}",
    "tags": ["recommended"],
    "description": "详细描述，包括营养价值和适合人群"
  }},
  {{
    "name": "菜品名称2",
    "category": "{request.category}",
    "tags": ["moderate"],
    "description": "详细描述，包括营养价值和适合人群"
  }},
  {{
    "name": "菜品名称3",
    "category": "{request.category}",
    "tags": ["recommended"],
    "description": "详细描述，包括营养价值和适合人群"
  }}
]

要求：
1. 生成3道不同的独立菜品，必须适合老年人（软烂易消化、营养均衡）
2. 菜品必须是独立的，不要与米饭、粥、面条等主食混合
3. 必须使用提供的食材（每道菜至少使用2种食材）
4. 3道菜应该有不同的烹饪方式（如红烧、清蒸、炒制、炖汤等）
5. 描述要包含营养价值和食用建议
6. 标签只能是：recommended（推荐）、moderate（适量）、limited（限制）、not_recommended（不建议）
7. 只返回JSON数组，不要有其他内容

参考现有菜品：
"""
    
    for ex in category_examples[:5]:
        prompt += f"- {ex['name']}（{ex['category']}）- {ex['tags']}：{ex['description'][:50]}...\n"
    
    try:
        # 从settings模块获取用户保存的LLM配置
        from ..services.llm_client import LLMClient
        from ..models import LLMSettings, LLMProvider
        from ..config import settings as app_settings
        import os
        import json
        
        # 加载用户保存的LLM设置
        SETTINGS_FILE = os.path.join(app_settings.DATA_DIR, "llm_settings.json")
        llm_settings_store = {}
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if content.strip():
                        llm_settings_store = json.loads(content)
            except Exception:
                pass
        
        # 查找默认配置或使用系统默认
        api_key = ""
        provider = app_settings.DEFAULT_LLM_PROVIDER
        model = app_settings.DEFAULT_LLM_MODEL
        base_url = app_settings.DEFAULT_LLM_BASE_URL
        
        for setting_id, setting in llm_settings_store.items():
            if setting.get("is_default"):
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
                break
            elif not api_key:  # 使用第一个找到的配置
                api_key = setting.get("api_key", "")
                provider = setting.get("provider", provider)
                model = setting.get("model", model)
                base_url = setting.get("base_url", base_url)
        
        if not api_key:
            return {
                "success": False,
                "error": "请先在模型设置页面配置并保存API密钥",
                "data": None
            }
        
        # 创建LLM配置
        llm_settings = LLMSettings(
            provider=LLMProvider(provider),
            api_key=api_key,
            model=model,
            base_url=base_url
        )
        
        # 创建LLM客户端
        llm_client = LLMClient(llm_settings)
        response = await llm_client.chat_completion("", prompt)
        response_text = llm_client.get_response_content(response)
        
        # 关闭客户端
        await llm_client.close()
        
        # 解析响应
        response_text = response_text.strip()
        if response_text.startswith("```"):
            response_text = re.sub(r'^```[a-z]*\n', '', response_text)
            response_text = re.sub(r'\n```$', '', response_text)
        
        # 尝试解析为数组
        if response_text.startswith("["):
            generated_dishes = json.loads(response_text)
        else:
            # 尝试提取JSON数组
            match = re.search(r'\[[\s\S]*\]', response_text)
            if match:
                generated_dishes = json.loads(match.group())
            else:
                raise ValueError("无法解析AI生成的菜品")
        
        # 验证和清理每个菜品
        valid_tags = ["recommended", "moderate", "limited", "not_recommended"]
        cleaned_dishes = []
        
        for dish in generated_dishes:
            if not isinstance(dish, dict) or "name" not in dish:
                continue
            
            # 验证标签
            if "tags" in dish:
                if isinstance(dish["tags"], str):
                    tag_map = {"推荐": "recommended", "适量": "moderate", "限制": "limited", "不建议": "not_recommended"}
                    dish["tags"] = [tag_map.get(t, "moderate") for t in dish["tags"].split(",")]
                dish["tags"] = [t for t in dish["tags"] if t in valid_tags]
                if not dish["tags"]:
                    dish["tags"] = ["moderate"]
            
            # 确保有描述
            if "description" not in dish or not dish["description"]:
                dish["description"] = f"使用{', '.join(request.ingredients)}制作的{category_name}，适合老年人食用。"
            
            cleaned_dishes.append(dish)
        
        return {
            "success": True,
            "data": {
                "generated_dishes": cleaned_dishes,
                "raw_response": response_text[:500]
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"AI生成失败: {str(e)}",
            "data": None
        }


@router.post("/save-generated")
async def save_generated_dish(request: DishSaveRequest) -> dict:
    """
    保存AI生成的菜品到菜品库
    
    Args:
        name: 菜品名称
        category: 分类ID
        tags: 标签列表
        description: 描述
    """
    data = load_dishes_data()
    
    # 验证分类
    category_ids = [cat["id"] for cat in data.get("categories", [])]
    if request.category not in category_ids:
        # 如果分类不存在，添加新分类
        new_cat = {"id": request.category, "name": CATEGORIES.get(request.category, request.category)}
        data["categories"].append(new_cat)
    
    # 验证标签
    tag_ids = [tag["id"] for tag in data.get("tags", [])]
    for tag in request.tags:
        if tag not in tag_ids:
            new_tag = {"id": tag, "name": TAGS.get(tag, tag)}
            data["tags"].append(new_tag)
    
    # 检查是否已存在
    for existing in data.get("dishes", []):
        if existing["name"] == request.name:
            return {
                "success": False,
                "message": f"菜品 '{request.name}' 已存在"
            }
    
    # 保存新菜品
    new_dish = {
        "name": request.name,
        "category": request.category,
        "tags": request.tags,
        "description": request.description
    }
    data["dishes"].append(new_dish)
    save_dishes_data(data)
    
    return {
        "success": True,
        "message": f"菜品 '{request.name}' 保存成功",
        "data": new_dish
    }


@router.get("/match-ingredients")
async def match_ingredients_to_dishes(
    ingredients: str,
    max_matches: int = 10
) -> dict:
    """
    查找可以用指定食材制作的菜品
    
    Args:
        ingredients: 逗号分隔的食材列表
        max_matches: 最大匹配数
    """
    ingredient_list = [i.strip().lower() for i in ingredients.split(",") if i.strip()]
    
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = {cat["id"]: cat["name"] for cat in data.get("categories", [])}
    
    matches = []
    for dish in dishes:
        dish_desc = dish.get("description", "").lower()
        dish_name = dish["name"].lower()
        
        # 统计匹配的食材
        matched_ings = []
        for ing in ingredient_list:
            if ing in dish_name or ing in dish_desc:
                matched_ings.append(ing)
        
        if matched_ings:
            matches.append({
                "name": dish["name"],
                "category": dish["category"],
                "category_name": categories.get(dish["category"], dish["category"]),
                "tags": dish.get("tags", []),
                "description": dish.get("description", ""),
                "matched_ingredients": matched_ings,
                "match_percentage": len(matched_ings) / len(ingredient_list) * 100
            })
    
    matches.sort(key=lambda x: (x["match_percentage"], len(x["matched_ingredients"])), reverse=True)
    
    return {
        "success": True,
        "data": {
            "input_ingredients": ingredient_list,
            "matches": matches[:max_matches],
            "total_matches": len(matches)
        }
    }
