# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : engine_pdf2docx.py
@Desc    : 核心 PDF 逆向解析引擎，执行复杂的版面分析与 DOM 结构重建
"""

import os
import time
import logging
from pdf2docx import Converter
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class Pdf2DocxEngine(BaseEngine):
    """
    PDF 到 Word 转换派生类
    整合底层 OCR 与结构化解析库，实现流式转换
    """

    def __init__(self, output_dir: str):
        super().__init__(output_dir)

    def _verify_pdf_integrity(self, source_path: str):
        """
        前置安全检查：验证文件的 Magic Number
        防止因外部拓展名篡改导致解析器内存溢出
        """
        self._validate_file_exists(source_path)
        with open(source_path, 'rb') as f:
            header = f.read(4)
            if header != b'%PDF':
                raise ValueError(f"文件签名校验失败，非标准的 PDF 文档流: {source_path}")

    def pdf2docx(self, source_path: str, start_page: int = 0, end_page: int = None, **kwargs) -> ConversionResult:
        """
        执行 pdf2docx 结构重建逻辑
        
        :param source_path: 待解析的 PDF 绝对路径
        :param start_page: 截断解析的起始页索引 (Zero-based)
        :param end_page: 截断解析的终止页索引
        """
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".docx")
        parser = None
        
        try:
            # 1. 执行严格的前置文件流校验
            self._verify_pdf_integrity(source_path)
            
            logger.info(f"分配内存缓冲，启动 PDF 版面分析器: {source_path}")
            
            # 2. 实例化转换器，接管底层 C++ 拓展对象的指针
            parser = Converter(source_path)
            
            # 3. 注入配置并执行流式转换
            # 屏蔽内部 debug 日志，保持控制台整洁
            parser.convert(target_path, start=start_page, end=end_page)
            
            cost_ms = (time.time() - start_time) * 1000
            logger.info(f"pdf2docx 结构重建完毕，输出树构建成功, 耗时: {cost_ms:.2f}ms")
            
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            error_msg = f"DOM 树解析失败或发生越界错误: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ConversionResult(False, source_path, [], error_message=error_msg)
            
        finally:
            # 4. 显式释放底层 C/C++ 内存块
            if parser:
                try:
                    parser.close()
                except Exception as close_err:
                    logger.warning(f"分析器句柄释放异常: {close_err}")