"""
报告生成服务
支持生成Markdown、Word、PDF格式的报告
"""
import os
import re
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False

from ..models import ReportFormat


class ReportGenerator:
    """报告生成器"""

    @staticmethod
    def generate(
        content: str,
        format_type: ReportFormat,
        output_path: Optional[str] = None,
        title: str = "营养风险评估报告"
    ) -> str:
        """
        生成报告

        Args:
            content: 报告内容（Markdown格式）
            format_type: 报告格式
            output_path: 输出路径，如果为None则自动生成
            title: 报告标题

        Returns:
            生成的文件路径
        """
        from ..config import settings
        
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # 使用配置的输出目录
            output_dir = settings.OUTPUT_DIR
            if not output_dir:
                output_dir = "/app/outputs"
            
            # 确保目录存在
            try:
                os.makedirs(output_dir, exist_ok=True)
                print(f"[ReportGenerator] 输出目录: {output_dir}")
            except Exception as e:
                print(f"[ReportGenerator] 创建输出目录失败: {e}")
                # 尝试使用临时目录
                output_dir = "/tmp"
                os.makedirs(output_dir, exist_ok=True)

            if format_type == ReportFormat.MARKDOWN:
                output_path = os.path.join(output_dir, f"report_{timestamp}.md")
            elif format_type == ReportFormat.WORD:
                output_path = os.path.join(output_dir, f"report_{timestamp}.docx")
            elif format_type == ReportFormat.PDF:
                output_path = os.path.join(output_dir, f"report_{timestamp}.pdf")
        
        print(f"[ReportGenerator] 生成报告到: {output_path}")

        if format_type == ReportFormat.MARKDOWN:
            return ReportGenerator._generate_markdown(content, output_path, title)
        elif format_type == ReportFormat.WORD:
            return ReportGenerator._generate_word(content, output_path, title)
        elif format_type == ReportFormat.PDF:
            return ReportGenerator._generate_pdf(content, output_path, title)
        else:
            raise ValueError(f"不支持的报告格式: {format_type}")

    @staticmethod
    def _generate_markdown(content: str, output_path: str, title: str) -> str:
        """生成Markdown报告"""
        header = f"""# {title}

**生成时间**: {datetime.now().strftime("%Y年%m月%d日 %H:%M")}

---

"""

        full_content = header + content

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(full_content)

        return output_path

    @staticmethod
    def _generate_word(content: str, output_path: str, title: str) -> str:
        """生成Word报告"""
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx库未安装，无法生成Word文件")

        doc = Document()

        # 添加标题
        title_para = doc.add_heading(title, 0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 添加生成时间
        time_para = doc.add_paragraph()
        time_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        time_run = time_para.add_run(f"生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}")
        time_run.font.size = Pt(10)
        time_run.font.color.rgb = RGBColor(128, 128, 128)

        doc.add_paragraph()  # 空行

        # 解析Markdown并转换为Word
        ReportGenerator._markdown_to_docx(content, doc)

        # 保存
        doc.save(output_path)
        return output_path

    @staticmethod
    def _markdown_to_docx(markdown_text: str, doc: Document):
        """将Markdown转换为Word文档"""
        lines = markdown_text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 标题
            if line.startswith('# '):
                doc.add_heading(line[2:], 1)
            elif line.startswith('## '):
                doc.add_heading(line[3:], 2)
            elif line.startswith('### '):
                doc.add_heading(line[4:], 3)
            elif line.startswith('#### '):
                doc.add_heading(line[5:], 4)

            # 表格
            elif line.startswith('|') and line.endswith('|'):
                # 简化的表格处理
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if cells and not all(c.replace('-', '').replace(':', '') == '' for c in cells):
                    para = doc.add_paragraph()
                    para.add_run(' | '.join(cells))

            # 列表
            elif line.startswith('- ') or line.startswith('* '):
                doc.add_paragraph(line[2:], style='List Bullet')
            elif re.match(r'^\d+\. ', line):
                doc.add_paragraph(re.sub(r'^\d+\. ', '', line), style='List Number')

            # 引用
            elif line.startswith('> '):
                para = doc.add_paragraph(line[2:])
                para.style = 'Quote'

            # 普通段落
            else:
                # 处理粗体和斜体
                para = doc.add_paragraph()
                ReportGenerator._add_formatted_text(para, line)

    @staticmethod
    def _add_formatted_text(para, text: str):
        """添加带格式的文本"""
        # 简单的粗体和斜体处理
        parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|__.*?__|_.*?_)', text)

        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                run = para.add_run(part[2:-2])
                run.bold = True
            elif part.startswith('*') and part.endswith('*'):
                run = para.add_run(part[1:-1])
                run.italic = True
            elif part.startswith('__') and part.endswith('__'):
                run = para.add_run(part[2:-2])
                run.bold = True
            elif part.startswith('_') and part.endswith('_'):
                run = para.add_run(part[1:-1])
                run.italic = True
            else:
                para.add_run(part)

    @staticmethod
    def _generate_pdf(content: str, output_path: str, title: str) -> str:
        """生成PDF报告"""
        if not WEASYPRINT_AVAILABLE:
            raise ImportError("weasyprint库未安装，无法生成PDF文件")

        # 将Markdown转换为HTML
        html_content = ReportGenerator._markdown_to_html(content, title)

        # 生成PDF
        HTML(string=html_content).write_pdf(output_path)

        return output_path

    @staticmethod
    def _markdown_to_html(markdown_text: str, title: str) -> str:
        """将Markdown转换为HTML"""
        html_parts = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            f"<title>{title}</title>",
            "<meta charset='utf-8'>",
            "<style>",
            ReportGenerator._get_pdf_styles(),
            "</style>",
            "</head>",
            "<body>",
            f"<h1>{title}</h1>",
            f"<p class='meta'>生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}</p>",
            "<hr>",
        ]

        # 简单的Markdown到HTML转换
        lines = markdown_text.split('\n')
        in_list = False
        list_type = None

        for line in lines:
            line = line.strip()
            if not line:
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                    list_type = None
                continue

            # 标题
            if line.startswith('# '):
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                html_parts.append(f"<h1>{ReportGenerator._escape_html(line[2:])}</h1>")
            elif line.startswith('## '):
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                html_parts.append(f"<h2>{ReportGenerator._escape_html(line[3:])}</h2>")
            elif line.startswith('### '):
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                html_parts.append(f"<h3>{ReportGenerator._escape_html(line[4:])}</h3>")

            # 列表
            elif line.startswith('- ') or line.startswith('* '):
                if not in_list or list_type != 'ul':
                    if in_list:
                        html_parts.append(f"</{list_type}>")
                    html_parts.append("<ul>")
                    in_list = True
                    list_type = 'ul'
                html_parts.append(f"<li>{ReportGenerator._format_inline(line[2:])}</li>")

            elif re.match(r'^\d+\. ', line):
                if not in_list or list_type != 'ol':
                    if in_list:
                        html_parts.append(f"</{list_type}>")
                    html_parts.append("<ol>")
                    in_list = True
                    list_type = 'ol'
                list_content = re.sub(r'^\d+\. ', '', line)
                html_parts.append(f"<li>{ReportGenerator._format_inline(list_content)}</li>")

            # 表格行
            elif line.startswith('|'):
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                # 简化的表格处理
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if cells and not all(c.replace('-', '').replace(':', '') == '' for c in cells):
                    html_parts.append("<p>" + " | ".join(ReportGenerator._escape_html(c) for c in cells) + "</p>")

            # 普通段落
            else:
                if in_list:
                    html_parts.append(f"</{list_type}>")
                    in_list = False
                    list_type = None
                html_parts.append(f"<p>{ReportGenerator._format_inline(line)}</p>")

        if in_list:
            html_parts.append(f"</{list_type}>")

        html_parts.extend(["</body>", "</html>"])

        return '\n'.join(html_parts)

    @staticmethod
    def _format_inline(text: str) -> str:
        """格式化行内元素"""
        # 粗体
        text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'__(.*?)__', r'<strong>\1</strong>', text)
        # 斜体
        text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', text)
        text = re.sub(r'_(.*?)_', r'<em>\1</em>', text)
        # 代码
        text = re.sub(r'`(.*?)`', r'<code>\1</code>', text)
        return ReportGenerator._escape_html(text)

    @staticmethod
    def _escape_html(text: str) -> str:
        """转义HTML特殊字符"""
        return (text
                .replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;'))

    @staticmethod
    def _get_pdf_styles() -> str:
        """获取PDF样式"""
        return """
            body {
                font-family: "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
                font-size: 12pt;
                line-height: 1.6;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
            }
            h1 {
                color: #667eea;
                text-align: center;
                border-bottom: 3px solid #667eea;
                padding-bottom: 10px;
            }
            h2 {
                color: #764ba2;
                border-bottom: 2px solid #764ba2;
                padding-bottom: 5px;
                margin-top: 30px;
            }
            h3 {
                color: #555;
                margin-top: 20px;
            }
            .meta {
                text-align: center;
                color: #888;
                font-size: 10pt;
            }
            ul, ol {
                margin-left: 20px;
            }
            li {
                margin-bottom: 5px;
            }
            strong {
                color: #333;
            }
            code {
                background: #f5f5f5;
                padding: 2px 5px;
                border-radius: 3px;
                font-family: monospace;
            }
            hr {
                border: none;
                border-top: 1px solid #ddd;
                margin: 20px 0;
            }
        """


# 便捷函数
def generate_report(
    content: str,
    format_type: str = "markdown",
    output_path: Optional[str] = None,
    title: str = "营养风险评估报告"
) -> str:
    """
    生成报告

    Args:
        content: 报告内容
        format_type: 格式类型 (markdown/word/pdf)
        output_path: 输出路径
        title: 报告标题

    Returns:
        生成的文件路径
    """
    format_map = {
        "markdown": ReportFormat.MARKDOWN,
        "md": ReportFormat.MARKDOWN,
        "word": ReportFormat.WORD,
        "docx": ReportFormat.WORD,
        "pdf": ReportFormat.PDF
    }

    fmt = format_map.get(format_type.lower(), ReportFormat.MARKDOWN)
    return ReportGenerator.generate(content, fmt, output_path, title)
