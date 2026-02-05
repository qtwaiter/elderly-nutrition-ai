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


# === 特殊功能路由（必须在通用路由之前）===
@router.get("/export")
async def export_dishes():
    from datetime import datetime
    data = load_dishes_data()
    return {"success": True, "data": {"export_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "total_count": len(data.get("dishes", [])), "categories": data.get("categories", []), "tags": data.get("tags", []), "dishes": data.get("dishes", [])}}


@router.get("/backups")
async def list_dish_backups():
    import glob
    from datetime import datetime
    backup_dir = DATA_DIR / "backups"
    if not backup_dir.exists():
        return {"success": True, "data": {"backups": []}}
    backup_files = sorted(glob.glob(str(backup_dir / "dishes_backup_*.json")), reverse=True)
    backups = []
    for f in backup_files:
        stat = Path(f).stat()
        backups.append({"filename": Path(f).name, "path": f, "size": stat.st_size, "created_time": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")})
    return {"success": True, "data": {"backups": backups}}


@router.post("/backup")
async def backup_dishes():
    from datetime import datetime
    import shutil
    if not DISHES_FILE.exists():
        raise HTTPException(status_code=404, detail="没有可备份的数据")
    backup_dir = DATA_DIR / "backups"
    backup_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"dishes_backup_{timestamp}.json"
    shutil.copy2(str(DISHES_FILE), str(backup_file))
    return {"success": True, "message": "备份成功", "data": {"backup_file": f"dishes_backup_{timestamp}.json", "backup_path": str(backup_file)}}


@router.post("/restore")
async def restore_dishes(file_path: str):
    import shutil
    from datetime import datetime
    full_path = Path(file_path)
    if not full_path.is_absolute():
        full_path = DATA_DIR / "backups" / file_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail=f"备份文件不存在: {file_path}")
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if "dishes" not in data:
                raise HTTPException(status_code=400, detail="无效的备份文件格式")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="无效的JSON文件")
    backup_dir = DATA_DIR / "backups"
    backup_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_backup = backup_dir / f"dishes_before_restore_{timestamp}.json"
    shutil.copy2(str(DISHES_FILE), str(current_backup))
    shutil.copy2(str(full_path), str(DISHES_FILE))
    return {"success": True, "message": f"恢复成功", "data": {"restored_file": file_path, "auto_backup": f"dishes_before_restore_{timestamp}.json"}}


@router.get("")
async def get_dishes(category: Optional[str] = None, tag: Optional[str] = None, search: Optional[str] = None, page: int = 1, page_size: int = 20) -> dict:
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
    return {"success": True, "data": {"dishes": dishes[start:start+page_size], "total": total, "page": page, "page_size": page_size}}


@router.get("/categories")
async def get_categories() -> dict:
    return {"success": True, "data": load_dishes_data().get("categories", [])}


@router.get("/tags")
async def get_tags() -> dict:
    return {"success": True, "data": load_dishes_data().get("tags", [])}


@router.get("/stats")
async def get_stats() -> dict:
    data = load_dishes_data()
    dishes = data.get("dishes", [])
    categories = data.get("categories", [])
    return {"success": True, "data": {"total": len(dishes), "categories": [{"id": cat["id"], "name": cat["name"], "count": len([d for d in dishes if d["category"] == cat["id"]])} for cat in categories]}}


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
    if any(existing["name"] == dish.name for existing in data.get("dishes", [])):
        raise HTTPException(status_code=400, detail="菜品名称已存在")
    category_ids = [cat["id"] for cat in data.get("categories", [])]
    if dish.category not in category_ids:
        raise HTTPException(status_code=400, detail="无效的分类")
    new_dish = {"name": dish.name, "category": dish.category, "tags": dish.tags, "description": dish.description}
    data["dishes"].append(new_dish)
    save_dishes_data(data)
    return {"success": True, "message": "创建成功", "data": new_dish}


@router.put("/{name}")
async def update_dish(name: str, dish: DishCreate) -> dict:
    data = load_dishes_data()
    for i, existing in enumerate(data.get("dishes", [])):
        if existing["name"] == name:
            data["dishes"][i] = {"name": dish.name, "category": dish.category, "tags": dish.tags, "description": dish.description}
            save_dishes_data(data)
            return {"success": True, "message": "更新成功"}
    raise HTTPException(status_code=404, detail="菜品不存在")


@router.delete("/{name}")
async def delete_dish(name: str) -> dict:
    data = load_dishes_data()
    original_count = len(data["dishes"])
    data["dishes"] = [d for d in data["dishes"] if d["name"] != name]
    if len(data["dishes"]) == original_count:
        raise HTTPException(status_code=404, detail="菜品不存在")
    save_dishes_data(data)
    return {"success": True, "message": "删除成功"}
