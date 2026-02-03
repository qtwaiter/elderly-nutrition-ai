"""
食材管理路由
提供食材的查看、添加、编辑、删除功能
"""
import os
import json
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..config import settings

router = APIRouter(prefix="/api/ingredients", tags=["食材管理"])

# 食材数据文件
INGREDIENTS_FILE = os.path.join(settings.DATA_DIR, "ingredients.json")

# 食材分类
CATEGORIES = {
    "vegetables": "蔬菜类",
    "meat": "肉类",
    "seafood": "海鲜类",
    "tofu": "豆制品",
    "dry_goods": "干货调料",
    "grains": "米面杂粮",
    "eggs_dairy": "蛋奶类",
    "fruits": "水果类"
}

# 所有可用的标签
ALL_TAGS = [
    "杂粮", "低GI", "禽类", "白肉", "低脂", "高脂", "限量", "油炸",
    "鱼类", "深海鱼", "Omega-3", "腌制品", "高钠", "禁用", "面食", "精制碳水",
    "花青素", "滋补", "虾类", "高蛋白", "豆制品", "带骨", "适量",
    "瓜果", "维生素", "低热量", "药材", "蛋类", "海鲜", "内脏",
    "干货", "菌菇", "提鲜", "多糖", "淀粉", "主食", "调味", "杀菌",
    "加工肉", "加工品", "调料", "含钠", "叶菜", "根茎", "膳食纤维",
    "水分", "养胃", "软烂", "辣椒", "维生素C", "高GI",
    "胡萝卜素", "番茄红素", "黏液蛋白", "降压", "铁",
    "叶酸", "大蒜素", "抗癌", "甜味", "润肺", "高钙",
    "坚果", "钙", "干果", "补血", "护眼", "安神", "清热",
    "高胆固醇", "心血管病禁忌", "胶原蛋白", "瘦肉", "红肉",
    "高糖", "地方特色", "海藻", "碘",
    "发酵", "香料", "膨松剂", "油脂", "银耳", "墨鱼", "蟹类",
    "螺类", "豆腐", "腐竹", "粉丝", "香肠", "热狗"
]


class IngredientCreateRequest(BaseModel):
    """创建食材请求"""
    name: str = Field(..., description="食材名称", min_length=1, max_length=50)
    category: str = Field(..., description="分类")
    tags: List[str] = Field(default_factory=list, description="标签列表")


class IngredientUpdateRequest(BaseModel):
    """更新食材请求"""
    name: Optional[str] = Field(None, description="食材名称", min_length=1, max_length=50)
    category: Optional[str] = Field(None, description="分类")
    tags: Optional[List[str]] = Field(None, description="标签列表")


class IngredientResponse(BaseModel):
    """食材响应"""
    id: int
    name: str
    category: str
    category_name: str
    tags: List[str]


def _load_ingredients():
    """加载食材数据"""
    try:
        if os.path.exists(INGREDIENTS_FILE):
            with open(INGREDIENTS_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    data = json.loads(content)
                    return data.get("ingredients", [])
                else:
                    return []
        else:
            return []
    except Exception as e:
        print(f"[Ingredients] 加载食材数据失败: {e}")
        return []


def _save_ingredients(ingredients):
    """保存食材数据，保留原始metadata"""
    try:
        # 尝试读取现有文件的metadata
        metadata = {
            "total_count": len(ingredients),
            "categories": CATEGORIES,
            "source": "2025年11-12月食材调料清单（去重汇总）",
            "extracted_date": "2025"
        }
        
        if os.path.exists(INGREDIENTS_FILE):
            try:
                with open(INGREDIENTS_FILE, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
                    if "metadata" in existing_data:
                        old_meta = existing_data.get("metadata", {})
                        metadata["source"] = old_meta.get("source", metadata["source"])
                        metadata["extracted_date"] = old_meta.get("extracted_date", metadata["extracted_date"])
            except:
                pass
        
        original_data = {
            "metadata": metadata,
            "ingredients": ingredients
        }
        
        os.makedirs(os.path.dirname(INGREDIENTS_FILE), exist_ok=True)
        with open(INGREDIENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(original_data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[Ingredients] 保存食材数据失败: {e}")
        return False


@router.get("")
async def get_ingredients(
    category: Optional[str] = Query(None, description="按分类筛选"),
    search: Optional[str] = Query(None, description="搜索食材名称"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量")
):
    """获取食材列表"""
    ingredients = _load_ingredients()
    
    if category:
        ingredients = [i for i in ingredients if i.get("category") == category]
    
    if search:
        search_lower = search.lower()
        ingredients = [i for i in ingredients if search_lower in i.get("name", "").lower()]
    
    ingredients.sort(key=lambda x: x.get("name", ""))
    
    total = len(ingredients)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_ingredients = ingredients[start:end]
    
    result = []
    for idx, ing in enumerate(paginated_ingredients):
        result.append({
            "id": start + idx + 1,
            "name": ing.get("name", ""),
            "category": ing.get("category", ""),
            "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")),
            "tags": ing.get("tags", [])
        })
    
    return {
        "success": True,
        "data": {
            "ingredients": result,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }
    }


@router.get("/all")
async def get_all_ingredients():
    """获取所有食材"""
    ingredients = _load_ingredients()
    
    result = []
    for idx, ing in enumerate(ingredients):
        result.append({
            "id": idx,
            "name": ing.get("name", ""),
            "category": ing.get("category", ""),
            "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")),
            "tags": ing.get("tags", [])
        })
    
    return {
        "success": True,
        "data": result
    }


@router.get("/categories")
async def get_categories():
    """获取所有分类"""
    categories = []
    for key, name in CATEGORIES.items():
        categories.append({"id": key, "name": name})
    
    return {"success": True, "data": categories}


@router.get("/tags")
async def get_all_tags():
    """获取所有可用标签"""
    return {"success": True, "data": ALL_TAGS}


@router.get("/stats")
async def get_ingredients_stats():
    """获取食材统计信息"""
    ingredients = _load_ingredients()
    
    category_stats = {}
    for ing in ingredients:
        cat = ing.get("category", "unknown")
        category_stats[cat] = category_stats.get(cat, 0) + 1
    
    categories = []
    for cat_id, count in category_stats.items():
        categories.append({
            "id": cat_id,
            "name": CATEGORIES.get(cat_id, cat_id),
            "count": count
        })
    
    categories.sort(key=lambda x: x["count"], reverse=True)
    
    return {
        "success": True,
        "data": {"total": len(ingredients), "categories": categories}
    }


@router.get("/{ingredient_name}")
async def get_ingredient(ingredient_name: str):
    """获取单个食材详情"""
    ingredients = _load_ingredients()
    
    for ing in ingredients:
        if ing.get("name") == ingredient_name:
            return {
                "success": True,
                "data": {
                    "name": ing.get("name", ""),
                    "category": ing.get("category", ""),
                    "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")),
                    "tags": ing.get("tags", [])
                }
            }
    
    raise HTTPException(status_code=404, detail="食材不存在")


@router.post("")
async def create_ingredient(request: IngredientCreateRequest):
    """创建新食材"""
    ingredients = _load_ingredients()
    
    for ing in ingredients:
        if ing.get("name") == request.name:
            raise HTTPException(status_code=400, detail=f"食材 '{request.name}' 已存在")
    
    if request.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"无效的分类: {request.category}")
    
    new_ingredient = {
        "name": request.name,
        "category": request.category,
        "tags": request.tags
    }
    
    ingredients.append(new_ingredient)
    
    if _save_ingredients(ingredients):
        return {
            "success": True,
            "message": f"食材 '{request.name}' 创建成功",
            "data": {
                "name": request.name,
                "category": request.category,
                "category_name": CATEGORIES.get(request.category, request.category),
                "tags": request.tags
            }
        }
    else:
        raise HTTPException(status_code=500, detail="保存失败")


@router.put("/{ingredient_name}")
async def update_ingredient(ingredient_name: str, request: IngredientUpdateRequest):
    """更新食材"""
    ingredients = _load_ingredients()
    
    index = -1
    for i, ing in enumerate(ingredients):
        if ing.get("name") == ingredient_name:
            index = i
            break
    
    if index == -1:
        raise HTTPException(status_code=404, detail="食材不存在")
    
    if request.category is not None and request.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"无效的分类: {request.category}")
    
    if request.name is not None:
        ingredients[index]["name"] = request.name
    if request.category is not None:
        ingredients[index]["category"] = request.category
    if request.tags is not None:
        ingredients[index]["tags"] = request.tags
    
    if _save_ingredients(ingredients):
        ing = ingredients[index]
        return {
            "success": True,
            "message": f"食材 '{ingredient_name}' 更新成功",
            "data": {
                "name": ing.get("name", ""),
                "category": ing.get("category", ""),
                "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")),
                "tags": ing.get("tags", [])
            }
        }
    else:
        raise HTTPException(status_code=500, detail="保存失败")


@router.delete("/{ingredient_name}")
async def delete_ingredient(ingredient_name: str):
    """删除食材"""
    ingredients = _load_ingredients()
    
    index = -1
    for i, ing in enumerate(ingredients):
        if ing.get("name") == ingredient_name:
            index = i
            break
    
    if index == -1:
        raise HTTPException(status_code=404, detail="食材不存在")
    
    deleted_name = ingredients[index]["name"]
    del ingredients[index]
    
    if _save_ingredients(ingredients):
        return {"success": True, "message": f"食材 '{deleted_name}' 删除成功"}
    else:
        raise HTTPException(status_code=500, detail="保存失败")


@router.post("/import")
async def import_ingredients(ingredients_data: List[dict]):
    """批量导入食材"""
    ingredients = _load_ingredients()
    
    added = 0
    skipped = 0
    
    for item in ingredients_data:
        name = item.get("name")
        category = item.get("category")
        tags = item.get("tags", [])
        
        if not name or not category:
            skipped += 1
            continue
        
        exists = False
        for ing in ingredients:
            if ing.get("name") == name:
                exists = True
                break
        
        if exists:
            skipped += 1
            continue
        
        ingredients.append({
            "name": name,
            "category": category,
            "tags": tags
        })
        added += 1
    
    if _save_ingredients(ingredients):
        return {
            "success": True,
            "message": f"导入完成：新增 {added} 个，跳过 {skipped} 个",
            "data": {"added": added, "skipped": skipped}
        }
    else:
        raise HTTPException(status_code=500, detail="保存失败")
