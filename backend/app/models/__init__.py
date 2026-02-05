"""
数据模型模块
"""
from .user import User, UserRole, UserStatus

# 重新导出原有的模型（保持兼容性）
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class FileType(str, Enum):
    """文件类型枚举"""
    EXCEL = "excel"
    WORD = "word"
    MARKDOWN = "markdown"
    TEXT = "text"


class ReportFormat(str, Enum):
    """报告格式枚举"""
    MARKDOWN = "markdown"
    WORD = "word"
    PDF = "pdf"


class LLMProvider(str, Enum):
    """大模型提供商枚举"""
    DEEPSEEK = "deepseek"
    KIMI = "kimi"
    QWEN = "qwen"
    OPENAI = "openai"
    CUSTOM = "custom"


class LLMSettings(BaseModel):
    """大模型设置"""
    provider: LLMProvider = Field(default=LLMProvider.DEEPSEEK, description="大模型提供商")
    api_key: str = Field(..., description="API密钥")
    model: str = Field(..., description="模型名称")
    base_url: Optional[str] = Field(default=None, description="自定义API基础URL")
    temperature: float = Field(default=0.7, ge=0, le=2, description="温度参数")
    max_tokens: int = Field(default=4000, ge=100, le=8000, description="最大生成token数")
    is_default: bool = Field(default=False, description="是否为默认设置")


class MenuItem(BaseModel):
    """菜单项"""
    meal_type: str = Field(..., description="餐次（早餐/午餐/晚餐）")
    date: Optional[str] = Field(default=None, description="日期")
    dishes: List[str] = Field(default_factory=list, description="菜品列表")


class WeeklyMenu(BaseModel):
    """周菜谱"""
    week_start: Optional[str] = Field(default=None, description="周开始日期")
    week_end: Optional[str] = Field(default=None, description="周结束日期")
    days: Dict[str, List[MenuItem]] = Field(default_factory=dict, description="每日菜单")
    raw_content: Optional[str] = Field(default=None, description="原始内容")


class RiskItem(BaseModel):
    """风险项"""
    dish_name: str = Field(..., description="菜品名称")
    risk_type: str = Field(..., description="风险类型")
    risk_level: str = Field(..., description="风险等级（高/中/低）")
    affected_diseases: List[str] = Field(default_factory=list, description="影响的疾病")
    affected_percentage: float = Field(..., description="影响人群比例")
    reason: str = Field(..., description="风险原因")
    suggestion: str = Field(..., description="改进建议")


class SubstituteDish(BaseModel):
    """替代菜品"""
    original_dish: str = Field(..., description="原菜品")
    substitute_dish: str = Field(..., description="替代菜品")
    cooking_method: str = Field(..., description="烹饪方法")
    benefits: str = Field(..., description="健康益处")
    suitable_for: List[str] = Field(default_factory=list, description="适用人群")


class NutritionAnalysis(BaseModel):
    """营养分析"""
    current_status: str = Field(..., description="当前状况")
    gaps: List[str] = Field(default_factory=list, description="营养缺口")
    recommendations: List[str] = Field(default_factory=list, description="补充建议")


class AnalysisResult(BaseModel):
    """分析结果"""
    id: Optional[str] = Field(default=None, description="分析ID")
    created_at: Optional[datetime] = Field(default_factory=datetime.now, description="创建时间")
    weekly_menu: WeeklyMenu = Field(..., description="周菜谱")
    summary: str = Field(..., description="核心结论摘要")
    risk_assessment: List[RiskItem] = Field(default_factory=list, description="风险评估")
    detailed_analysis: str = Field(..., description="详细分析")
    substitute_dishes: List[SubstituteDish] = Field(default_factory=list, description="替代菜品")
    nutrition_analysis: Optional[NutritionAnalysis] = Field(default=None, description="营养分析")
    execution_checklist: List[str] = Field(default_factory=list, description="执行清单")
    raw_response: Optional[str] = Field(default=None, description="原始LLM响应")


class AnalysisRequest(BaseModel):
    """分析请求"""
    file_content: Optional[str] = Field(default=None, description="文件内容")
    file_path: Optional[str] = Field(default=None, description="文件路径")
    file_type: Optional[FileType] = Field(default=None, description="文件类型")
    llm_settings: Optional[LLMSettings] = Field(default=None, description="LLM设置")


class AnalysisResponse(BaseModel):
    """分析响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="消息")
    data: Optional[AnalysisResult] = Field(default=None, description="分析结果")
    error: Optional[str] = Field(default=None, description="错误信息")


class DownloadRequest(BaseModel):
    """下载请求"""
    analysis_id: str = Field(..., description="分析ID")
    format: ReportFormat = Field(default=ReportFormat.MARKDOWN, description="下载格式")


class SystemStatus(BaseModel):
    """系统状态"""
    status: str = Field(..., description="状态")
    version: str = Field(..., description="版本")
    ingredients_count: int = Field(..., description="食材数量")
    elderly_count: int = Field(..., description="老人数量")
    default_llm: Optional[str] = Field(default=None, description="默认LLM")


__all__ = [
    # 用户模型
    "User", "UserRole", "UserStatus",
    # 原有模型
    "FileType", "ReportFormat", "LLMProvider", "LLMSettings",
    "MenuItem", "WeeklyMenu", "RiskItem", "SubstituteDish",
    "NutritionAnalysis", "AnalysisResult", "AnalysisRequest",
    "AnalysisResponse", "DownloadRequest", "SystemStatus"
]
