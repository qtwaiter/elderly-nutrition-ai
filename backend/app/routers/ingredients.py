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

INGREDIENTS_FILE = os.path.join(settings.DATA_DIR, "ingredients.json")

CATEGORIES = {
    "vegetables": "蔬菜类", "meat": "肉类", "seafood": "海鲜类", "tofu": "豆制品",
    "dry_goods": "干货调料", "grains": "米面杂粮", "eggs_dairy": "蛋奶类", "fruits": "水果类"
}

ALL_TAGS = ["杂粮", "低GI", "禽类", "白肉", "低脂", "高脂", "限量", "油炸", "鱼类", "深海鱼", "Omega-3", "腌制品", "高钠", "禁用", "面食", "精制碳水", "花青素", "滋补", "虾类", "高蛋白", "豆制品", "带骨", "适量", "瓜果", "维生素", "低热量", "药材", "蛋类", "海鲜", "内脏", "干货", "菌菇", "提鲜", "多糖", "淀粉", "主食", "调味", "杀菌", "加工肉", "加工品", "调料", "含钠", "叶菜", "根茎", "膳食纤维", "水分", "养胃", "软烂", "辣椒", "维生素C", "高GI", "胡萝卜素", "番茄红素", "黏液蛋白", "降压", "铁", "叶酸", "大蒜素", "抗癌", "甜味", "润肺", "高钙", "坚果", "钙", "干果", "补血", "护眼", "安神", "清热", "高胆固醇", "心血管病禁忌", "胶原蛋白", "瘦肉", "红肉", "高糖", "地方特色", "海藻", "碘", "发酵", "香料", "膨松剂", "油脂", "银耳", "墨鱼", "蟹类", "螺类", "豆腐", "腐竹", "粉丝", "香肠", "热狗"]


class IngredientCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    category: str = Field(...)
    tags: List[str] = Field(default_factory=list)


class IngredientUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    category: Optional[str] = Field(None)
    tags: Optional[List[str]] = Field(None)


def _load_ingredients():
    try:
        if os.path.exists(INGREDIENTS_FILE):
            with open(INGREDIENTS_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
                if content.strip():
                    return json.loads(content).get("ingredients", [])
        return []
    except Exception as e:
        print(f"[Ingredients] 加载食材数据失败: {e}")
        return []


def _save_ingredients(ingredients):
    try:
        metadata = {"total_count": len(ingredients), "categories": CATEGORIES, "source": "2025年11-12月食材调料清单", "extracted_date": "2025"}
        if os.path.exists(INGREDIENTS_FILE):
            try:
                with open(INGREDIENTS_FILE, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
                    if "metadata" in existing_data:
                        old_meta = existing_data.get("metadata", {})
                        metadata["source"] = old_meta.get("source", metadata["source"])
                        metadata["extracted_date"] = old_meta.get("extracted_date", metadata["extracted_date"])
            except: pass
        original_data = {"metadata": metadata, "ingredients": ingredients}
        os.makedirs(os.path.dirname(INGREDIENTS_FILE), exist_ok=True)
        with open(INGREDIENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(original_data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[Ingredients] 保存食材数据失败: {e}")
        return False


# === 特殊功能路由（必须在通用路由之前）===
@router.get("/export")
async def export_ingredients():
    from datetime import datetime
    ingredients = _load_ingredients()
    return {"success": True, "data": {"export_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "total_count": len(ingredients), "categories": CATEGORIES, "all_tags": ALL_TAGS, "ingredients": ingredients}}


@router.get("/backups")
async def list_backups():
    import glob
    from datetime import datetime
    backup_dir = os.path.join(settings.DATA_DIR, "backups")
    if not os.path.exists(backup_dir):
        return {"success": True, "data": {"backups": []}}
    backup_files = sorted(glob.glob(os.path.join(backup_dir, "ingredients_backup_*.json")), reverse=True)
    backups = []
    for f in backup_files:
        stat = os.stat(f)
        backups.append({"filename": os.path.basename(f), "path": f, "size": stat.st_size, "created_time": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")})
    return {"success": True, "data": {"backups": backups}}


@router.post("/backup")
async def backup_ingredients():
    from datetime import datetime
    import shutil
    if not os.path.exists(INGREDIENTS_FILE):
        raise HTTPException(status_code=404, detail="没有可备份的数据")
    backup_dir = os.path.join(settings.DATA_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"ingredients_backup_{timestamp}.json")
    shutil.copy2(INGREDIENTS_FILE, backup_file)
    return {"success": True, "message": "备份成功", "data": {"backup_file": f"ingredients_backup_{timestamp}.json", "backup_path": backup_file}}


@router.post("/restore")
async def restore_ingredients(file_path: str):
    import shutil
    from datetime import datetime
    full_path = file_path if os.path.isabs(full_path) else os.path.join(settings.DATA_DIR, "backups", file_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail=f"备份文件不存在: {file_path}")
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if "ingredients" not in data:
                raise HTTPException(status_code=400, detail="无效的备份文件格式")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="无效的JSON文件")
    backup_dir = os.path.join(settings.DATA_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_backup = os.path.join(backup_dir, f"ingredients_before_restore_{timestamp}.json")
    shutil.copy2(INGREDIENTS_FILE, current_backup)
    shutil.copy2(full_path, INGREDIENTS_FILE)
    return {"success": True, "message": f"恢复成功，已自动备份当前数据到: ingredients_before_restore_{timestamp}.json", "data": {"restored_file": file_path, "auto_backup": f"ingredients_before_restore_{timestamp}.json"}}


@router.get("")
async def get_ingredients(category: Optional[str] = Query(None), search: Optional[str] = Query(None), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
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
    result = []
    for idx, ing in enumerate(ingredients[start:end]):
        result.append({"id": start + idx + 1, "name": ing.get("name", ""), "category": ing.get("category", ""), "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")), "tags": ing.get("tags", [])})
    return {"success": True, "data": {"ingredients": result, "total": total, "page": page, "page_size": page_size, "total_pages": (total + page_size - 1) // page_size}}


@router.get("/all")
async def get_all_ingredients():
    ingredients = _load_ingredients()
    return {"success": True, "data": [{"id": idx, "name": ing.get("name", ""), "category": ing.get("category", ""), "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")), "tags": ing.get("tags", [])} for idx, ing in enumerate(ingredients)]}


@router.get("/categories")
async def get_categories():
    return {"success": True, "data": [{"id": key, "name": name} for key, name in CATEGORIES.items()]}


@router.get("/tags")
async def get_all_tags():
    return {"success": True, "data": ALL_TAGS}


@router.get("/stats")
async def get_ingredients_stats():
    ingredients = _load_ingredients()
    category_stats = {}
    for ing in ingredients:
        cat = ing.get("category", "unknown")
        category_stats[cat] = category_stats.get(cat, 0) + 1
    categories = [{"id": cat_id, "name": CATEGORIES.get(cat_id, cat_id), "count": count} for cat_id, count in category_stats.items()]
    categories.sort(key=lambda x: x["count"], reverse=True)
    return {"success": True, "data": {"total": len(ingredients), "categories": categories}}


@router.get("/{ingredient_name}")
async def get_ingredient(ingredient_name: str):
    ingredients = _load_ingredients()
    for ing in ingredients:
        if ing.get("name") == ingredient_name:
            return {"success": True, "data": {"name": ing.get("name", ""), "category": ing.get("category", ""), "category_name": CATEGORIES.get(ing.get("category", ""), ing.get("category", "")), "tags": ing.get("tags", [])}}
    raise HTTPException(status_code=404, detail="食材不存在")


@router.post("")
async def create_ingredient(request: IngredientCreateRequest):
    ingredients = _load_ingredients()
    for ing in ingredients:
        if ing.get("name") == request.name:
            raise HTTPException(status_code=400, detail=f"食材 '{request.name}' 已存在")
    if request.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"无效的分类: {request.category}")
    ingredients.append({"name": request.name, "category": request.category, "tags": request.tags})
    if _save_ingredients(ingredients):
        return {"success": True, "message": f"食材 '{request.name}' 创建成功", "data": {"name": request.name, "category": request.category, "category_name": CATEGORIES.get(request.category, request.category), "tags": request.tags}}
    raise HTTPException(status_code=500, detail="保存失败")


@router.put("/{ingredient_name}")
async def update_ingredient(ingredient_name: str, request: IngredientUpdateRequest):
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
        return {"success": True, "message": f"食材 '{ingredient_name}' 更新成功", "data": {"name": ingredients[index].get("name", ""), "category": ingredients[index].get("category", ""), "category_name": CATEGORIES.get(ingredients[index].get("category", ""), ingredients[index].get("category", "")), "tags": ingredients[index].get("tags", [])}}
    raise HTTPException(status_code=500, detail="保存失败")


@router.delete("/{ingredient_name}")
async def delete_ingredient(ingredient_name: str):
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
    raise HTTPException(status_code=500, detail="保存失败")


@router.post("/import")
async def import_ingredients(ingredients_data: List[dict]):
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
        if any(ing.get("name") == name for ing in ingredients):
            skipped += 1
            continue
        ingredients.append({"name": name, "category": category, "tags": tags})
        added += 1
    if _save_ingredients(ingredients):
        return {"success": True, "message": f"导入完成：新增 {added} 个，跳过 {skipped} 个", "data": {"added": added, "skipped": skipped}}
    raise HTTPException(status_code=500, detail="保存失败")
