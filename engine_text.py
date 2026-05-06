# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : engine_text.py
@Desc    : 文本字符集解析引擎，负责 Markdown/TXT 等无排版文本流的 PDF 矢量化重绘
"""

import os
import time
import logging
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class TextEngine(BaseEngine):
    """文本渲染引擎，基于画布坐标系重绘字符"""

    def txt2pdf(self, source_path: str, **kwargs) -> ConversionResult:
        """纯文本/Markdown 解析并绘制为 PDF"""
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".pdf")
        
        try:
            self._validate_file_exists(source_path)
            
            # 读取文本流并兼容多种编码
            text_content = ""
            for encoding in ['utf-8', 'gbk', 'utf-16']:
                try:
                    with open(source_path, 'r', encoding=encoding) as f:
                        text_content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
                    
            if not text_content:
                raise ValueError("文本解码失败或文件为空")

            # 初始化 ReportLab A4 画布
            c = canvas.Canvas(target_path, pagesize=A4)
            width, height = A4
            margin = 50
            y_position = height - margin
            
            # 由于 ReportLab 默认不支持中文字体自动换行，这里实现简易的字符分块流式渲染
            textobject = c.beginText()
            textobject.setTextOrigin(margin, y_position)
            
            # 兼容中文字体，如果系统中找不到会退化为英文字体
            try:
                from reportlab.pdfbase.ttfonts import TTFont
                from reportlab.pdfbase import pdfmetrics
                # 尝试挂载系统自带的黑体
                pdfmetrics.registerFont(TTFont('SimHei', 'simhei.ttf'))
                textobject.setFont("SimHei", 12)
            except Exception:
                textobject.setFont("Helvetica", 12)

            # 解析换行符并限制单行字符上限
            lines = text_content.split('\n')
            max_chars_per_line = 45 
            
            for line in lines:
                # 超长字符串自动截断换行
                while len(line) > max_chars_per_line:
                    textobject.textLine(line[:max_chars_per_line])
                    line = line[max_chars_per_line:]
                    y_position -= 15
                    if y_position < margin: # 触发物理分页
                        c.drawText(textobject)
                        c.showPage()
                        textobject = c.beginText()
                        textobject.setTextOrigin(margin, height - margin)
                        y_position = height - margin
                
                textobject.textLine(line)
                y_position -= 15
                if y_position < margin:
                    c.drawText(textobject)
                    c.showPage()
                    textobject = c.beginText()
                    textobject.setTextOrigin(margin, height - margin)
                    y_position = height - margin

            c.drawText(textobject)
            c.save()
            
            cost_ms = (time.time() - start_time) * 1000
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            logger.error(f"文本排版引擎异常: {e}")
            return ConversionResult(False, source_path, [], error_message=str(e))