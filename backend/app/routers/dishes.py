"""
菜品库管理API
"""
import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/api/dishes", tags=["菜品管理"])

DATA_DIR = Path(__file__).parent.parent.parent / "data"
DISHES_FILE = DATA_DIR / "dishes.json"


def load_dishes_data() -> dict:
    if not DISHES_FILE.exists():
        return {"categories": [], "tags": [], "dishes": []}
    try:
        with open(DISHES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"categories": [], "tags": [], "dishes": []}


def save_dishes_data(data: dict) -> None:
    with open(DISHES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class DishCreate(BaseModel):
    name: str
    category: str
    tags: List[str]
    description: str


@router.get("")
async def get_dishes(
    category: Optional[str] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20
) -> dict:
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = {cat["id"]: cat["name"] for cat in data.get("categories", [])}
    
    if category:
        dishes = [d for d in dishes if d["category"] == category]
    if tag:
        dishes = [d for d in dishes if tag in d.get("tags", [])]
    if search:
        search_lower = search.lower()
        dishes = [d for d in dishes if search_lower in d["name"].lower()]
    
    for dish in dishes:
        dish["category_name"] = categories.get(dish["category"], dish["category"])
    
    total = len(dishes)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_dishes = dishes[start:end]
    
    return {"success": True, "data": {"dishes": paginated_dishes, "total": total, "page": page, "page_size": page_size}}


@router.get("/categories")
async def get_categories() -> dict:
    data = load_dishes_data()
    return {"success": True, "data": data.get("categories", [])}


@router.get("/tags")
async def get_tags() -> dict:
    data = load_dishes_data()
    return {"success": True, "data": data.get("tags", [])}


@router.get("/stats")
async def get_stats() -> dict:
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = data.get("categories", [])
    
    category_stats = []
    for cat in categories:
        cat_id = cat["id"]
        count = len([d for d in dishes if d["category"] == cat_id])
        category_stats.append({"id": cat_id, "name": cat["name"], "count": count})
    
    total = len(dishes)
    recommended = len([d for d in dishes if "recommended" in d.get("tags", [])])
    moderate = len([d for d in dishes if "moderate" in d.get("tags", [])])
    limited = len([d for d in dishes if "limited" in d.get("tags", [])])
    not_recommended = len([d for d in dishes if "not_recommended" in d.get("tags", [])])
    
    return {"success": True, "data": {"total": total, "recommended": recommended, "moderate": moderate, "limited": limited, "not_recommended": not_recommended, "categories": category_stats}}


@router.get("/{name}")
async def get_dish(name: str) -> dict:
    data = load_dishes_data()
    categories = {cat["id"]: cat["name"] for cat in data.get("categories", [])}
    
    for dish in data.get("dishes", []):
        if dish["name"] == name:
            dish["category_name"] = categories.get(dish["category"], dish["category"])
            return {"success": True, "data": dish}
    
    raise HTTPException(status_code=404, detail="菜品不存在")


@router.post("")
async def create_dish(dish: DishCreate) -> dict:
    data = load_dishes_data()
    
    for existing in data.get("dishes", []):
        if existing["name"] == dish.name:
            raise HTTPException(status_code=400, detail="菜品名称已存在")
    
    category_ids = [cat["id"] for cat in data.get("categories", [])]
    if dish.category not in category_ids:
        raise HTTPException(status_code=400, detail="无效的分类")
    
    tag_ids = [tag["id"] for tag in data.get("tags", [])]
    for tag in dish.tags:
        if tag not in tag_ids:
            raise HTTPException(status_code=400, detail=f"无效的标签: {tag}")
    
    new_dish = {"name": dish.name, "category": dish.category, "tags": dish.tags, "description": dish.description}
    data["dishes"].append(new_dish)
    save_dishes_data(data)
    
    return {"success": True, "message": "创建成功", "data": new_dish}


@router.put("/{name}")
async def update_dish(name: str, dish: DishCreate) -> dict:
    data = load_dishes_data()
    
    category_ids = [cat["id"] for cat in data.get("categories", [])]
    if dish.category not in category_ids:
        raise HTTPException(status_code=400, detail="无效的分类")
    
    tag_ids = [tag["id"] for tag in data.get("tags", [])]
    for tag in dish.tags:
        if tag not in tag_ids:
            raise HTTPException(status_code=400, detail=f"无效的标签: {tag}")
    
    updated = False
    for i, existing in enumerate(data.get("dishes", [])):
        if existing["name"] == name:
            data["dishes"][i] = {"name": dish.name, "category": dish.category, "tags": dish.tags, "description": dish.description}
            updated = True
            break
    
    if not updated:
        raise HTTPException(status_code=404, detail="菜品不存在")
    
    save_dishes_data(data)
    return {"success": True, "message": "更新成功"}


@router.delete("/{name}")
async def delete_dish(name: str) -> dict:
    data = load_dishes_data()
    
    original_count = len(data["dishes"])
    data["dishes"] = [d for d in data["dishes"] if d["name"] != name]
    
    if len(data["dishes"]) == original_count:
        raise HTTPException(status_code=404, detail="菜品不存在")
    
    save_dishes_data(data)
    return {"success": True, "message": "删除成功"}
