"""
大模型调用客户端
支持多种大模型API：DeepSeek、Kimi、Qwen、OpenAI、自定义
"""
import os
import json
from typing import Optional, Dict, Any, List, AsyncGenerator
import httpx
from ..models import LLMSettings, LLMProvider
from ..config import settings


class LLMClient:
    """大模型客户端"""

    def __init__(self, llm_settings: Optional[LLMSettings] = None):
        """
        初始化LLM客户端

        Args:
            llm_settings: LLM设置，如果为None则使用默认设置
        """
        if llm_settings is None:
            # 使用默认设置
            llm_settings = LLMSettings(
                provider=LLMProvider(settings.DEFAULT_LLM_PROVIDER),
                api_key=settings.DEFAULT_LLM_API_KEY or "",
                model=settings.DEFAULT_LLM_MODEL,
                base_url=settings.DEFAULT_LLM_BASE_URL
            )

        self.settings = llm_settings
        self.client = httpx.AsyncClient(timeout=120.0)

    def _get_base_url(self) -> str:
        """获取API基础URL"""
        if self.settings.base_url:
            return self.settings.base_url

        # 使用内置配置
        provider_config = settings.BUILTIN_PROVIDERS.get(self.settings.provider.value, {})
        return provider_config.get("base_url", "")

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json"
        }

    def _build_messages(self, prompt: str) -> List[Dict[str, str]]:
        """构建消息列表（合并后的单提示词）"""
        return [
            {"role": "user", "content": prompt}
        ]

    async def chat_completion(
        self,
        prompt: str,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        调用聊天补全API

        Args:
            prompt: 合并后的提示词内容
            stream: 是否流式输出

        Returns:
            API响应
        """
        base_url = self._get_base_url()
        if not base_url:
            raise ValueError(f"未配置{self.settings.provider.value}的API基础URL")

        url = f"{base_url}/chat/completions"

        payload = {
            "model": self.settings.model,
            "messages": self._build_messages(prompt),
            "temperature": self.settings.temperature,
            "max_tokens": self.settings.max_tokens,
            "stream": stream
        }

        try:
            response = await self.client.post(
                url,
                headers=self._get_headers(),
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise Exception(f"LLM API调用失败: {str(e)}")

    async def chat_completion_stream(
        self,
        prompt: str
    ) -> AsyncGenerator[str, None]:
        """
        流式调用聊天补全API

        Args:
            prompt: 合并后的提示词内容

        Yields:
            生成的文本片段
        """
        base_url = self._get_base_url()
        if not base_url:
            raise ValueError(f"未配置{self.settings.provider.value}的API基础URL")

        url = f"{base_url}/chat/completions"

        payload = {
            "model": self.settings.model,
            "messages": self._build_messages(prompt),
            "temperature": self.settings.temperature,
            "max_tokens": self.settings.max_tokens,
            "stream": True
        }

        try:
            async with self.client.stream(
                "POST",
                url,
                headers=self._get_headers(),
                json=payload
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break

                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

        except httpx.HTTPError as e:
            raise Exception(f"LLM API流式调用失败: {str(e)}")

    def get_response_content(self, response: Dict[str, Any]) -> str:
        """从响应中提取内容"""
        try:
            return response["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            return ""

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()


class NutritionAnalysisPromptBuilder:
    """营养分析提示词构建器"""

    @staticmethod
    def build_system_prompt(data_store) -> str:
        """构建系统提示词"""
        stats = data_store.get_statistics()
        ingredients_sample = data_store.get_ingredients_list()[:20]
        high_priority_diseases = data_store.get_high_priority_diseases()

        ingredients_list = "\n".join([f"- {i['name']} ({', '.join(i.get('tags', [])[:3])})" for i in ingredients_sample])

        diseases_info = "\n".join([
            f"- {d['name']}: {d['percentage']}% ({d['count']}人) - {', '.join(d.get('dietary_requirements', [])[:2])}"
            for d in high_priority_diseases[:5]
        ])

        return f"""你是一位资深的养老机构首席营养师，拥有丰富的公共卫生营养学背景。

## 机构基本情况
- 在院老人总数：{stats['elderly_count']}人
- 可用食材种类：{stats['ingredients_count']}种

## 主要慢性病分布（需重点关注）
{diseases_info}

## 可用食材示例（共{stats['ingredients_count']}种）
{ingredients_list}
... 等共{stats['ingredients_count']}种食材

## 你的专业能力
1. 精通公共卫生营养学、老年营养学及慢性病膳食干预
2. 能够解读老年人群健康数据，并将其与膳食内容进行关联分析
3. 擅长从群体营养角度，识别菜谱中潜在的宏量及微量营养素风险
4. 能够提供具体、可量化、操作性强的膳食优化建议

## 分析要求
1. 必须基于群体营养和风险预防的视角
2. 所有结论和建议都必须紧密结合提供的健康数据
3. 优先分析和处理对大多数老人（特别是慢病患者）影响最广、危害最大的风险点
4. 提出的改进建议必须是具体、可执行的，便于厨房工作人员理解和操作

## 输出格式要求
请严格按照以下结构输出分析报告：

1. **核心结论**：用2-3句话总结出本周菜谱最突出的三大共性营养风险和主要营养缺陷

2. **菜谱风险等级评估**：以表格形式汇总所有识别出的风险点
   - 包含列：风险类别、风险等级(高/中/低)、影响老人比例、建议优先级

3. **详细风险分析与改进建议**：对优先级最高的3-4个风险点进行详细分析
   - 现状：指出该风险在菜谱中出现的具体菜品和频率
   - 风险：结合老人患病比例，说明该风险对相应慢病老人的具体危害
   - 改进建议：提供具体、可操作的优化建议

4. **关键营养素补充建议**：分析菜谱中可能缺失的关键营养素，并提供具体的补充措施

5. **总结**：对本次评估进行简要总结

请使用Markdown格式输出完整的分析报告。"""

    @staticmethod
    def build_user_prompt(weekly_menu: Dict[str, Any], data_store) -> str:
        """构建用户提示词"""
        # 格式化菜单内容
        menu_text = ""
        if weekly_menu.get("days"):
            for day, meals in weekly_menu["days"].items():
                menu_text += f"\n### {day}\n"
                for meal in meals:
                    menu_text += f"- {meal['meal_type']}: {', '.join(meal['dishes'])}\n"
        else:
            menu_text = weekly_menu.get("raw_content", "未提供菜单内容")

        # 获取健康数据摘要
        challenges = data_store.get_nutrition_challenges()
        challenges_text = "\n".join([
            f"- {c['challenge']}: 影响{c['affected_population']}，{c['requirement']}"
            for c in challenges[:5]
        ])

        return f"""请对以下周菜谱进行营养风险评估：

## 本周菜谱
{menu_text}

## 关键营养挑战
{challenges_text}

请基于上述信息，生成完整的营养风险评估报告。"""


# 便捷函数
async def analyze_menu_with_llm(
    weekly_menu: Dict[str, Any],
    data_store,
    llm_settings: Optional[LLMSettings] = None,
    prompt_template: Optional[Dict[str, Any]] = None
) -> str:
    """
    使用LLM分析菜单

    Args:
        weekly_menu: 周菜谱数据
        data_store: 数据存储实例
        llm_settings: LLM设置
        prompt_template: 可选的提示词模板

    Returns:
        分析报告文本
    """
    client = LLMClient(llm_settings)

    try:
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

        # 格式化菜单内容
        menu_text = ""
        if weekly_menu.get("days"):
            for day, meals in weekly_menu["days"].items():
                menu_text += f"\n### {day}\n"
                for meal in meals:
                    menu_text += f"- {meal['meal_type']}: {', '.join(meal['dishes'])}\n"
        else:
            menu_text = weekly_menu.get("raw_content", "未提供菜单内容")

        # 构建合并后的提示词
        if prompt_template and prompt_template.get("system_prompt"):
            # 使用自定义提示词模板
            prompt = prompt_template["system_prompt"]

            # 替换所有占位符
            prompt = prompt.replace("{elderly_count}", str(stats['elderly_count']))
            prompt = prompt.replace("{ingredients_count}", str(stats['ingredients_count']))
            prompt = prompt.replace("{ingredients_list}", ingredients_list)
            prompt = prompt.replace("{diseases_info}", diseases_info)
            prompt = prompt.replace("{challenges}", challenges_text)
            prompt = prompt.replace("{menu_content}", menu_text)
        else:
            # 使用默认提示词（合并系统提示词和用户提示词）
            system_prompt = NutritionAnalysisPromptBuilder.build_system_prompt(data_store)
            user_prompt = NutritionAnalysisPromptBuilder.build_user_prompt(weekly_menu, data_store)
            prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

        # 调用LLM
        response = await client.chat_completion(prompt)
        content = client.get_response_content(response)

        return content
    finally:
        await client.close()
