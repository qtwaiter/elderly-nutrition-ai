"""
文件上传路由
"""
import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

from ..models import FileType, WeeklyMenu
from ..services.file_parser import FileParser, parse_menu_file
from ..config import settings

router = APIRouter(prefix="/api/upload", tags=["文件上传"])


@router.post("/")
async def upload_file(
    file: UploadFile = File(...),
    file_type: Optional[str] = Form(None)
):
    """
    上传文件并解析

    Args:
        file: 上传的文件
        file_type: 文件类型（可选，自动检测）

    Returns:
        解析后的菜单数据
    """
    # 检查文件大小
    file_size = 0
    content = await file.read()
    file_size = len(content)

    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"文件大小超过限制（最大{settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB）"
        )

    # 检查文件扩展名
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file_ext}。支持的类型: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )

    # 保存文件
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)

    file_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file_id}{file_ext}"
    file_path = os.path.join(upload_dir, safe_filename)

    try:
        with open(file_path, "wb") as f:
            f.write(content)

        # 解析文件
        detected_type = FileParser.detect_file_type(file_path)

        # 如果指定了文件类型，使用指定的类型
        if file_type:
            type_map = {
                "excel": FileType.EXCEL,
                "word": FileType.WORD,
                "markdown": FileType.MARKDOWN,
                "text": FileType.TEXT
            }
            detected_type = type_map.get(file_type.lower(), detected_type)

        # 解析菜单
        menu = FileParser.parse_file(file_path, detected_type)
        
        # 如果结构化解析失败但有原始内容，仍然返回成功
        menu_dict = menu.dict()
        if not menu_dict.get("days") and menu_dict.get("raw_content"):
            print(f"[Upload] 文件 {file.filename} 未解析出结构化数据，但保留原始内容用于AI分析")

        return {
            "success": True,
            "message": "文件上传并解析成功",
            "data": {
                "file_id": file_id,
                "filename": file.filename,
                "file_type": detected_type.value,
                "file_size": file_size,
                "file_path": file_path,
                "menu": menu_dict
            }
        }

    except Exception as e:
        # 清理上传的文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"文件解析失败: {str(e)}")


@router.post("/content")
async def upload_content(
    content: str = Form(...),
    content_type: str = Form("markdown")
):
    """
    直接上传文本内容

    Args:
        content: 文本内容
        content_type: 内容类型（markdown/text）

    Returns:
        解析后的菜单数据
    """
    try:
        from ..services.file_parser import parse_menu_content

        file_id = str(uuid.uuid4())
        menu = parse_menu_content(content, content_type)

        return {
            "success": True,
            "message": "内容解析成功",
            "data": {
                "file_id": file_id,
                "content_type": content_type,
                "menu": menu.dict()
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"内容解析失败: {str(e)}")


@router.get("/supported-types")
async def get_supported_types():
    """获取支持的文件类型"""
    return {
        "success": True,
        "data": {
            "extensions": settings.ALLOWED_EXTENSIONS,
            "max_size": settings.MAX_UPLOAD_SIZE,
            "max_size_mb": settings.MAX_UPLOAD_SIZE / 1024 / 1024
        }
    }
