"""
PDF生成器模块 - 支持中文
使用ReportLab生成支持中文的PDF简历
"""
import os
import re
from pathlib import Path
from typing import Optional, Dict, Any, List

# ReportLab导入
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, mm
    from reportlab.lib.colors import HexColor, black
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


class ChinesePDFGenerator:
    """中文PDF生成器"""
    
    # 中文字体搜索路径
    FONT_PATHS = [
        # Windows系统字体
        "C:/Windows/Fonts/simhei.ttf",  # 黑体
        "C:/Windows/Fonts/simsun.ttc",  # 宋体
        "C:/Windows/Fonts/simkai.ttf",  # 楷体
        "C:/Windows/Fonts/msyh.ttc",    # 微软雅黑
        "C:/Windows/Fonts/msyhbd.ttc",  # 微软雅黑粗体
        # Linux系统字体
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        # macOS系统字体
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        # 项目本地字体
        "./fonts/simhei.ttf",
        "./fonts/simsun.ttc",
        "./fonts/NotoSansCJK-Regular.ttc",
    ]
    
    def __init__(self):
        self.chinese_font = None
        self.chinese_font_bold = None
        self._register_chinese_fonts()
    
    def _register_chinese_fonts(self):
        """注册中文字体"""
        if not HAS_REPORTLAB:
            return
        
        # 查找可用的中文字体
        font_found = False
        for font_path in self.FONT_PATHS:
            if os.path.exists(font_path):
                try:
                    font_name = os.path.basename(font_path).split('.')[0]
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    self.chinese_font = font_name
                    print(f"[PDF Generator] 注册中文字体: {font_name} ({font_path})")
                    font_found = True
                    break
                except Exception as e:
                    print(f"[PDF Generator] 字体注册失败 {font_path}: {e}")
                    continue
        
        # 尝试注册粗体
        for font_path in self.FONT_PATHS:
            if 'bold' in font_path.lower() or 'bd' in font_path.lower():
                if os.path.exists(font_path):
                    try:
                        font_name = os.path.basename(font_path).split('.')[0]
                        pdfmetrics.registerFont(TTFont(font_name, font_path))
                        self.chinese_font_bold = font_name
                        print(f"[PDF Generator] 注册中文粗体: {font_name}")
                        break
                    except:
                        continue
        
        if not font_found:
            print("[PDF Generator] 警告: 未找到中文字体，PDF可能显示乱码")
            self.chinese_font = 'Helvetica'
            self.chinese_font_bold = 'Helvetica-Bold'
    
    def generate_resume_pdf(self, file_path: str, content: str, 
                           metadata: Optional[Dict] = None) -> bool:
        """
        生成中文简历PDF
        
        Args:
            file_path: PDF文件路径
            content: 简历内容（Markdown格式）
            metadata: 元数据
            
        Returns:
            是否成功
        """
        if not HAS_REPORTLAB:
            print("[PDF Generator] 错误: ReportLab未安装")
            return False
        
        try:
            doc = SimpleDocTemplate(
                file_path,
                pagesize=A4,
                rightMargin=20*mm,
                leftMargin=20*mm,
                topMargin=20*mm,
                bottomMargin=20*mm
            )
            
            # 创建样式
            styles = self._create_styles()
            story = []
            
            # 解析Markdown内容
            elements = self._parse_markdown(content, styles)
            story.extend(elements)
            
            # 构建PDF
            doc.build(story)
            print(f"[PDF Generator] PDF生成成功: {file_path}")
            return True
            
        except Exception as e:
            print(f"[PDF Generator] PDF生成失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _create_styles(self) -> Dict[str, ParagraphStyle]:
        """创建中文样式"""
        styles = {}
        
        # 标题样式
        styles['title'] = ParagraphStyle(
            'ChineseTitle',
            fontName=self.chinese_font_bold or self.chinese_font,
            fontSize=20,
            leading=28,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor=HexColor('#2c3e50')
        )
        
        # 一级标题
        styles['heading1'] = ParagraphStyle(
            'ChineseHeading1',
            fontName=self.chinese_font_bold or self.chinese_font,
            fontSize=14,
            leading=20,
            spaceBefore=16,
            spaceAfter=10,
            textColor=HexColor('#2c3e50'),
            borderPadding=(0, 0, 5, 0),
            borderWidth=0,
            borderColor=HexColor('#3498db')
        )
        
        # 二级标题
        styles['heading2'] = ParagraphStyle(
            'ChineseHeading2',
            fontName=self.chinese_font_bold or self.chinese_font,
            fontSize=12,
            leading=18,
            spaceBefore=12,
            spaceAfter=6,
            textColor=HexColor('#34495e')
        )
        
        # 三级标题
        styles['heading3'] = ParagraphStyle(
            'ChineseHeading3',
            fontName=self.chinese_font_bold or self.chinese_font,
            fontSize=11,
            leading=16,
            spaceBefore=8,
            spaceAfter=4,
            textColor=HexColor('#555555')
        )
        
        # 正文
        styles['body'] = ParagraphStyle(
            'ChineseBody',
            fontName=self.chinese_font,
            fontSize=10.5,
            leading=16,
            spaceBefore=3,
            spaceAfter=3,
            firstLineIndent=0
        )
        
        # 列表项
        styles['list'] = ParagraphStyle(
            'ChineseList',
            fontName=self.chinese_font,
            fontSize=10.5,
            leading=16,
            spaceBefore=2,
            spaceAfter=2,
            leftIndent=20
        )
        
        # 强调文本
        styles['emphasis'] = ParagraphStyle(
            'ChineseEmphasis',
            fontName=self.chinese_font_bold or self.chinese_font,
            fontSize=10.5,
            leading=16,
            textColor=HexColor('#2980b9')
        )
        
        return styles
    
    def _parse_markdown(self, content: str, styles: Dict) -> List:
        """解析Markdown内容为PDF元素"""
        elements = []
        lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            if not line:
                elements.append(Spacer(1, 0.1*inch))
                i += 1
                continue
            
            # 处理标题
            if line.startswith('# '):
                text = self._clean_markdown(line[2:])
                elements.append(Paragraph(text, styles['title']))
                elements.append(Spacer(1, 0.1*inch))
            
            elif line.startswith('## '):
                text = self._clean_markdown(line[3:])
                elements.append(Paragraph(text, styles['heading1']))
            
            elif line.startswith('### '):
                text = self._clean_markdown(line[4:])
                elements.append(Paragraph(text, styles['heading2']))
            
            elif line.startswith('#### '):
                text = self._clean_markdown(line[5:])
                elements.append(Paragraph(text, styles['heading3']))
            
            # 处理列表
            elif line.startswith('- ') or line.startswith('* '):
                text = self._clean_markdown(line[2:])
                elements.append(Paragraph(f"• {text}", styles['list']))
            
            elif re.match(r'^\d+\.\s', line):
                text = self._clean_markdown(re.sub(r'^\d+\.\s', '', line))
                elements.append(Paragraph(line, styles['list']))
            
            # 处理分隔线
            elif line == '---' or line == '***':
                elements.append(Spacer(1, 0.2*inch))
            
            # 普通段落
            else:
                text = self._clean_markdown(line)
                elements.append(Paragraph(text, styles['body']))
            
            elements.append(Spacer(1, 0.05*inch))
            i += 1
        
        return elements
    
    def _clean_markdown(self, text: str) -> str:
        """清理Markdown标记，转换为适合PDF的格式"""
        if not text:
            return ""
        
        # 处理加粗 **text**
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        
        # 处理斜体 *text*
        text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
        
        # 处理行内代码 `code`
        text = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', text)
        
        # 处理链接 [text](url)
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
        
        # 转义XML特殊字符
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        
        # 恢复我们添加的XML标签
        text = text.replace('&lt;b&gt;', '<b>')
        text = text.replace('&lt;/b&gt;', '</b>')
        text = text.replace('&lt;i&gt;', '<i>')
        text = text.replace('&lt;/i&gt;', '</i>')
        text = text.replace('&lt;font ', '<font ')
        text = text.replace('&lt;/font&gt;', '</font>')
        text = text.replace('"&gt;', '">')
        
        return text


# 全局PDF生成器实例
_pdf_generator: Optional[ChinesePDFGenerator] = None


def get_pdf_generator() -> ChinesePDFGenerator:
    """获取PDF生成器单例"""
    global _pdf_generator
    if _pdf_generator is None:
        _pdf_generator = ChinesePDFGenerator()
    return _pdf_generator


def generate_resume_pdf(file_path: str, content: str, 
                       metadata: Optional[Dict] = None) -> bool:
    """
    便捷函数：生成中文简历PDF
    
    Args:
        file_path: PDF文件路径
        content: 简历内容
        metadata: 元数据
        
    Returns:
        是否成功
    """
    generator = get_pdf_generator()
    return generator.generate_resume_pdf(file_path, content, metadata)
