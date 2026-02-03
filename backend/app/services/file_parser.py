"""
文件解析服务
支持Excel、Word、Markdown、文本文件的解析
"""
import os
import re
from typing import Optional, Dict, Any, List
from pathlib import Path
import tempfile

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

from ..models import FileType, WeeklyMenu, MenuItem


class FileParser:
    """文件解析器"""

    @staticmethod
    def detect_file_type(file_path: str) -> FileType:
        """检测文件类型"""
        ext = Path(file_path).suffix.lower()

        if ext in ['.xlsx', '.xls']:
            return FileType.EXCEL
        elif ext == '.docx':
            return FileType.WORD
        elif ext == '.md':
            return FileType.MARKDOWN
        elif ext == '.txt':
            return FileType.TEXT
        else:
            raise ValueError(f"不支持的文件类型: {ext}")

    @staticmethod
    def parse_file(file_path: str, file_type: Optional[FileType] = None) -> WeeklyMenu:
        """解析文件"""
        if file_type is None:
            file_type = FileParser.detect_file_type(file_path)

        if file_type == FileType.EXCEL:
            return FileParser.parse_excel(file_path)
        elif file_type == FileType.WORD:
            return FileParser.parse_word(file_path)
        elif file_type == FileType.MARKDOWN:
            return FileParser.parse_markdown(file_path)
        elif file_type == FileType.TEXT:
            return FileParser.parse_text(file_path)
        else:
            raise ValueError(f"不支持的文件类型: {file_type}")

    @staticmethod
    def parse_excel(file_path: str) -> WeeklyMenu:
        """解析Excel文件"""
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas库未安装，无法解析Excel文件")

        menu = WeeklyMenu()

        try:
            # 读取所有sheet
            xls = pd.ExcelFile(file_path)

            for sheet_name in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet_name)

                # 尝试识别菜谱结构
                # 常见的列名：日期、餐次、菜品、早餐、午餐、晚餐
                content = df.to_string()
                menu.raw_content = (menu.raw_content or "") + f"\n\n=== {sheet_name} ===\n" + content

                # 尝试提取结构化数据
                days = FileParser._extract_days_from_text(content)
                if days:
                    menu.days.update(days)

        except Exception as e:
            menu.raw_content = f"解析Excel失败: {e}"

        return menu

    @staticmethod
    def parse_word(file_path: str) -> WeeklyMenu:
        """解析Word文件"""
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx库未安装，无法解析Word文件")

        menu = WeeklyMenu()

        try:
            doc = Document(file_path)
            content = []

            for para in doc.paragraphs:
                content.append(para.text)

            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text for cell in row.cells]
                    content.append(" | ".join(row_text))

            full_content = "\n".join(content)
            menu.raw_content = full_content

            # 提取结构化数据
            days = FileParser._extract_days_from_text(full_content)
            if days:
                menu.days = days

        except Exception as e:
            menu.raw_content = f"解析Word失败: {e}"

        return menu

    @staticmethod
    def parse_markdown(file_path: str) -> WeeklyMenu:
        """解析Markdown文件"""
        menu = WeeklyMenu()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            menu.raw_content = content

            # 提取结构化数据
            days = FileParser._extract_days_from_markdown(content)
            if days:
                menu.days = days

        except Exception as e:
            menu.raw_content = f"解析Markdown失败: {e}"

        return menu

    @staticmethod
    def parse_text(file_path: str) -> WeeklyMenu:
        """解析文本文件"""
        menu = WeeklyMenu()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            menu.raw_content = content

            # 提取结构化数据
            days = FileParser._extract_days_from_text(content)
            if days:
                menu.days = days

        except Exception as e:
            menu.raw_content = f"解析文本失败: {e}"

        return menu

    @staticmethod
    def _extract_days_from_markdown(content: str) -> Dict[str, List[MenuItem]]:
        """从Markdown内容中提取每日菜单"""
        days = {}

        # 匹配周一到周日
        day_patterns = [
            r'#{1,3}\s*周[一二三四五六日].*?\n',
            r'#{1,3}\s*星期[一二三四五六日].*?\n',
            r'周[一二三四五六日][：:]',
            r'星期[一二三四五六日][：:]'
        ]

        # 简单的按天分割
        lines = content.split('\n')
        current_day = None
        current_meal = None

        day_map = {
            '周一': 'monday', '周二': 'tuesday', '周三': 'wednesday',
            '周四': 'thursday', '周五': 'friday', '周六': 'saturday', '周日': 'sunday',
            '星期一': 'monday', '星期二': 'tuesday', '星期三': 'wednesday',
            '星期四': 'thursday', '星期五': 'friday', '星期六': 'saturday', '星期日': 'sunday'
        }

        meal_keywords = {
            '早餐': 'breakfast',
            '午餐': 'lunch',
            '晚餐': 'dinner'
        }

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测日期
            for cn_day, en_day in day_map.items():
                if cn_day in line and ('周' in line or '星期' in line):
                    current_day = en_day
                    if current_day not in days:
                        days[current_day] = []
                    break

            # 检测餐次
            for cn_meal, en_meal in meal_keywords.items():
                if cn_meal in line:
                    current_meal = en_meal
                    # 提取菜品（在冒号或顿号后面）
                    dishes_text = line.split('：')[-1] if '：' in line else line.split(':')[-1]
                    dishes = [d.strip() for d in dishes_text.split('、') if d.strip()]

                    if current_day and dishes:
                        days[current_day].append(MenuItem(
                            meal_type=en_meal,
                            dishes=dishes
                        ))
                    break

        return days

    @staticmethod
    def _extract_days_from_text(content: str) -> Dict[str, List[MenuItem]]:
        """从文本内容中提取每日菜单"""
        # 复用Markdown解析逻辑
        return FileParser._extract_days_from_markdown(content)

    @staticmethod
    def parse_content_directly(content: str, file_type: FileType = FileType.TEXT) -> WeeklyMenu:
        """直接解析内容（不通过文件）"""
        menu = WeeklyMenu()
        menu.raw_content = content

        if file_type == FileType.MARKDOWN:
            days = FileParser._extract_days_from_markdown(content)
        else:
            days = FileParser._extract_days_from_text(content)

        if days:
            menu.days = days

        return menu


# 便捷函数
def parse_menu_file(file_path: str) -> WeeklyMenu:
    """解析菜单文件"""
    return FileParser.parse_file(file_path)


def parse_menu_content(content: str, file_type: str = "text") -> WeeklyMenu:
    """解析菜单内容"""
    # 如果是 raw 类型，直接返回原始内容，不做结构化解析
    if file_type.lower() == "raw":
        menu = WeeklyMenu()
        menu.raw_content = content
        return menu
    
    type_map = {
        "text": FileType.TEXT,
        "markdown": FileType.MARKDOWN,
        "md": FileType.MARKDOWN
    }
    ft = type_map.get(file_type.lower(), FileType.TEXT)
    return FileParser.parse_content_directly(content, ft)
