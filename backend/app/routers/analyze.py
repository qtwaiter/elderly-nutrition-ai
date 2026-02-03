"""
分析路由
处理菜谱分析请求
"""
import os
import uuid
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks, Form
from pydantic import BaseModel, Field

from ..models import (
    LLMSettings, AnalysisRequest, AnalysisResponse,
    AnalysisResult, ReportFormat
)
from ..services.data_store import get_data_store
from ..services.file_parser import parse_menu_file, parse_menu_content
from ..services.llm_client import analyze_menu_with_llm, LLMClient, NutritionAnalysisPromptBuilder
from ..services.report_generator import generate_report
from ..config import settings

router = APIRouter(prefix="/api/analyze", tags=["菜谱分析"])

# 存储分析结果（生产环境应使用数据库）
analysis_results = {}


class AnalyzeRequest(BaseModel):
    """分析请求"""
    file_path: Optional[str] = Field(default=None, description="文件路径")
    content: Optional[str] = Field(default=None, description="文本内容")
    content_type: Optional[str] = Field(default="markdown", description="内容类型")
    llm_settings: Optional[LLMSettings] = Field(default=None, description="LLM设置")
    prompt_template_id: Optional[str] = Field(default=None, description="提示词模板ID")


@router.post("/", response_model=AnalysisResponse)
async def analyze_menu(request: AnalyzeRequest):
    """
    分析菜谱

    根据上传的文件或内容，调用大模型进行营养风险评估
    支持自定义提示词模板
    """
    try:
        data_store = get_data_store()

        # 获取提示词模板
        prompt_template = None
        if request.prompt_template_id:
            from ..routers.settings import prompt_template_store
            if request.prompt_template_id in prompt_template_store:
                prompt_template = prompt_template_store[request.prompt_template_id]

        # 获取菜单数据
        menu = None
        if request.file_path:
            if not os.path.exists(request.file_path):
                raise HTTPException(status_code=404, detail="文件不存在")
            menu = parse_menu_file(request.file_path)
            # 如果文件解析没有结构化数据，但有原始内容，直接使用原始内容分析
            if not menu.days and menu.raw_content:
                print(f"[Analyze] 文件解析无结构化数据，使用原始内容分析")
                from ..services.llm_client import LLMClient, NutritionAnalysisPromptBuilder
                
                client = LLMClient(request.llm_settings)
                
                # 构建合并后的提示词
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

                if prompt_template and prompt_template.get("system_prompt"):
                    prompt = prompt_template["system_prompt"]
                    # 替换所有占位符
                    prompt = prompt.replace("{elderly_count}", str(stats['elderly_count']))
                    prompt = prompt.replace("{ingredients_count}", str(stats['ingredients_count']))
                    prompt = prompt.replace("{ingredients_list}", ingredients_list)
                    prompt = prompt.replace("{diseases_info}", diseases_info)
                    prompt = prompt.replace("{challenges}", challenges_text)
                    prompt = prompt.replace("{menu_content}", menu.raw_content)
                else:
                    system_prompt = NutritionAnalysisPromptBuilder.build_system_prompt(data_store)
                    user_prompt = f"""请对以下周菜谱进行营养风险评估：

## 本周菜谱（原始文本）
{menu.raw_content}

## 关键营养挑战
{challenges_text}

请基于上述信息，生成完整的营养风险评估报告。
注意：菜谱文本可能格式不规整，请根据内容自行理解分析。"""
                    prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

                # 调用LLM
                response = await client.chat_completion(prompt)
                analysis_content = client.get_response_content(response)
                await client.close()
                
                # 生成分析ID
                analysis_id = str(uuid.uuid4())
                
                # 构建分析结果
                result = AnalysisResult(
                    id=analysis_id,
                    created_at=datetime.now(),
                    weekly_menu={"raw_content": menu.raw_content},
                    summary=_extract_summary(analysis_content),
                    detailed_analysis=analysis_content,
                    raw_response=analysis_content,
                    prompt_template_id=request.prompt_template_id
                )
                
                # 保存结果
                analysis_results[analysis_id] = result.dict()
                
                return AnalysisResponse(
                    success=True,
                    message="分析完成",
                    data=result
                )
        elif request.content:
            menu = parse_menu_content(request.content, request.content_type)
        else:
            raise HTTPException(status_code=400, detail="请提供文件路径或内容")
        
        if menu is None:
            raise HTTPException(status_code=500, detail="菜单解析失败")

        # 调用LLM进行分析
        llm_settings = request.llm_settings
        
        # 检查LLM配置
        if llm_settings is None or not llm_settings.api_key:
            # 尝试从已保存的设置中获取默认配置
            from ..routers.settings import llm_settings_store
            default_setting = None
            for sid, s in llm_settings_store.items():
                if s.get("is_default"):
                    default_setting = s
                    break
            
            if default_setting:
                # 使用已保存的配置
                llm_settings = LLMSettings(**default_setting)
            elif not settings.DEFAULT_LLM_API_KEY:
                raise HTTPException(
                    status_code=400, 
                    detail="未配置大模型API密钥，请先在'模型设置'中添加API配置"
                )
        
        analysis_content = await analyze_menu_with_llm(
            menu.dict(),
            data_store,
            llm_settings,
            prompt_template
        )

        # 生成分析ID
        analysis_id = str(uuid.uuid4())

        # 构建分析结果
        result = AnalysisResult(
            id=analysis_id,
            created_at=datetime.now(),
            weekly_menu=menu,
            summary=_extract_summary(analysis_content),
            detailed_analysis=analysis_content,
            raw_response=analysis_content,
            prompt_template_id=request.prompt_template_id
        )

        # 保存结果
        analysis_results[analysis_id] = result.dict()

        return AnalysisResponse(
            success=True,
            message="分析完成",
            data=result
        )

    except HTTPException:
        raise
    except Exception as e:
        return AnalysisResponse(
            success=False,
            message="分析失败",
            error=str(e)
        )


@router.post("/stream")
async def analyze_menu_stream(request: AnalyzeRequest):
    """
    流式分析菜谱

    以流式方式返回分析结果（SSE）
    """
    from fastapi.responses import StreamingResponse

    async def generate():
        try:
            data_store = get_data_store()

            # 获取菜单数据
            if request.file_path:
                if not os.path.exists(request.file_path):
                    yield f"data: {json.dumps({'error': '文件不存在'}, ensure_ascii=False)}\n\n"
                    return
                menu = parse_menu_file(request.file_path)
            elif request.content:
                menu = parse_menu_content(request.content, request.content_type)
            else:
                yield f"data: {json.dumps({'error': '请提供文件路径或内容'}, ensure_ascii=False)}\n\n"
                return

            # 构建提示词
            from ..services.llm_client import LLMClient, NutritionAnalysisPromptBuilder

            client = LLMClient(request.llm_settings)
            system_prompt = NutritionAnalysisPromptBuilder.build_system_prompt(data_store)
            user_prompt = NutritionAnalysisPromptBuilder.build_user_prompt(menu.dict(), data_store)
            prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

            # 流式调用
            async for chunk in client.chat_completion_stream(prompt):
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/{analysis_id}")
async def get_analysis_result(analysis_id: str):
    """获取分析结果"""
    if analysis_id not in analysis_results:
        raise HTTPException(status_code=404, detail="分析结果不存在")

    return {
        "success": True,
        "data": analysis_results[analysis_id]
    }


@router.post("/{analysis_id}/download")
async def download_report(
    analysis_id: str,
    format: str = "markdown"
):
    """
    下载分析报告

    Args:
        analysis_id: 分析ID
        format: 报告格式 (markdown/word/pdf)
    """
    print(f"[Download] 收到下载请求: analysis_id={analysis_id}, format={format}")
    
    if analysis_id not in analysis_results:
        print(f"[Download] 分析结果不存在: {analysis_id}")
        raise HTTPException(status_code=404, detail="分析结果不存在")

    try:
        result = analysis_results[analysis_id]
        content = result.get("detailed_analysis", "")
        print(f"[Download] 分析内容长度: {len(content)} 字符")

        if not content:
            raise HTTPException(status_code=404, detail="分析内容为空")

        # 生成报告
        print(f"[Download] 开始生成报告，格式: {format}")
        output_path = generate_report(
            content=content,
            format_type=format,
            title="养老机构菜谱营养风险评估报告"
        )
        
        print(f"[Download] 报告生成成功: {output_path}")

        # 检查文件是否存在
        if not os.path.exists(output_path):
            print(f"[Download] 文件不存在: {output_path}")
            raise HTTPException(status_code=500, detail="报告文件生成失败")

        # 返回文件
        from fastapi.responses import FileResponse

        media_types = {
            "markdown": "text/markdown",
            "word": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "pdf": "application/pdf"
        }

        ext_map = {
            "markdown": ".md",
            "word": ".docx",
            "pdf": ".pdf"
        }

        filename = f"营养风险评估报告_{datetime.now().strftime('%Y%m%d')}{ext_map.get(format, '.md')}"
        print(f"[Download] 返回文件: {filename}")

        return FileResponse(
            path=output_path,
            filename=filename,
            media_type=media_types.get(format, "application/octet-stream")
        )

    except ImportError as e:
        print(f"[Download] 缺少依赖库: {e}")
        raise HTTPException(status_code=500, detail=f"缺少依赖库: {str(e)}")
    except Exception as e:
        print(f"[Download] 报告生成失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"报告生成失败: {str(e)}")


@router.get("/history/list")
async def get_analysis_history(limit: int = 10):
    """获取分析历史"""
    history = []
    for analysis_id, result in sorted(
        analysis_results.items(),
        key=lambda x: x[1].get("created_at", ""),
        reverse=True
    )[:limit]:
        history.append({
            "id": analysis_id,
            "created_at": result.get("created_at"),
            "summary": result.get("summary", "")[:100] + "..."
        })

    return {
        "success": True,
        "data": history
    }


def _extract_summary(content: str) -> str:
    """从分析内容中提取摘要"""
    # 尝试提取核心结论部分
    lines = content.split("\n")
    summary_lines = []

    in_summary = False
    for line in lines:
        if "核心结论" in line or "总结" in line:
            in_summary = True
            continue

        if in_summary:
            if line.strip() and not line.startswith("#"):
                summary_lines.append(line.strip())
            if len(summary_lines) >= 3:
                break

    if summary_lines:
        return " ".join(summary_lines)

    # 如果没有找到摘要，返回前200字符
    return content[:200] + "..." if len(content) > 200 else content


@router.post("/raw")
async def analyze_raw_text(
    content: str = Form(..., description="原始菜谱文本"),
    llm_settings: Optional[LLMSettings] = None,
    prompt_template_id: Optional[str] = Form(default=None, description="提示词模板ID")
):
    """
    直接分析原始文本
    
    不需要严格的格式，大模型会直接理解并分析文本内容
    支持自定义提示词模板
    """
    try:
        data_store = get_data_store()
        
        # 获取提示词模板
        prompt_template = None
        if prompt_template_id:
            from ..routers.settings import prompt_template_store
            if prompt_template_id in prompt_template_store:
                prompt_template = prompt_template_store[prompt_template_id]
        
        # 检查LLM配置
        if llm_settings is None or not llm_settings.api_key:
            from ..routers.settings import llm_settings_store
            default_setting = None
            for sid, s in llm_settings_store.items():
                if s.get("is_default"):
                    default_setting = s
                    break
            
            if default_setting:
                llm_settings = LLMSettings(**default_setting)
            else:
                raise HTTPException(
                    status_code=400, 
                    detail="未配置大模型API密钥，请先在'模型设置'中添加API配置"
                )
        
        # 构建提示词，直接传递原始文本
        from ..services.llm_client import LLMClient

        client = LLMClient(llm_settings)

        # 获取数据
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
        if prompt_template and prompt_template.get("system_prompt"):
            prompt = prompt_template["system_prompt"]
            # 替换所有占位符
            prompt = prompt.replace("{elderly_count}", str(stats['elderly_count']))
            prompt = prompt.replace("{ingredients_count}", str(stats['ingredients_count']))
            prompt = prompt.replace("{ingredients_list}", ingredients_list)
            prompt = prompt.replace("{diseases_info}", diseases_info)
            prompt = prompt.replace("{challenges}", challenges_text)
            prompt = prompt.replace("{menu_content}", content)
        else:
            system_prompt = NutritionAnalysisPromptBuilder.build_system_prompt(data_store)
            user_prompt = f"""请对以下周菜谱进行营养风险评估：

## 本周菜谱（原始文本）
{content}

## 关键营养挑战
{challenges_text}

请基于上述信息，生成完整的营养风险评估报告。
注意：菜谱文本可能格式不规整，请根据内容自行理解分析。"""
            prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

        # 调用LLM
        response = await client.chat_completion(prompt)
        analysis_content = client.get_response_content(response)
        await client.close()
        
        # 生成分析ID
        analysis_id = str(uuid.uuid4())
        
        # 构建分析结果
        result = AnalysisResult(
            id=analysis_id,
            created_at=datetime.now(),
            weekly_menu={"raw_content": content},
            summary=_extract_summary(analysis_content),
            detailed_analysis=analysis_content,
            raw_response=analysis_content,
            prompt_template_id=prompt_template_id
        )
        
        # 保存结果
        analysis_results[analysis_id] = result.dict()
        
        return AnalysisResponse(
            success=True,
            message="分析完成",
            data=result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        return AnalysisResponse(
            success=False,
            message="分析失败",
            error=str(e)
        )
