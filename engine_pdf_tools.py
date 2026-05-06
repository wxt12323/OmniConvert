# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : engine_pdf_tools.py
@Desc    : PDF 物理层解析与重组引擎，支持拆分、合并、加密与多模态数据提取
"""

import os
import time
import fitz  # PyMuPDF
import logging
from typing import List
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class PdfToolsEngine(BaseEngine):
    """处理 PDF 文档的页面流与元数据"""

    def pdf_split(self, source_path: str, **kwargs) -> ConversionResult:
        """将 PDF 拆分为多个单页文件"""
        start_time = time.time()
        output_files = []
        doc = None
        try:
            self._validate_file_exists(source_path)
            doc = fitz.open(source_path)
            base_name = os.path.splitext(os.path.basename(source_path))[0]
            split_dir = os.path.join(self.output_dir, f"{base_name}_split")
            os.makedirs(split_dir, exist_ok=True)
            
            for page_num in range(len(doc)):
                target_path = os.path.join(split_dir, f"page_{page_num+1}.pdf")
                new_doc = fitz.open()
                new_doc.insert_pdf(doc, from_page=page_num, to_page=page_num)
                new_doc.save(target_path)
                new_doc.close()
                output_files.append(target_path)
                
            return ConversionResult(True, source_path, output_files, cost_time_ms=(time.time()-start_time)*1000)
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=str(e))
        finally:
            if doc: doc.close()

    def pdf2txt(self, source_path: str, **kwargs) -> ConversionResult:
        """剥离排版，极速提取 PDF 中的纯文本流"""
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".txt")
        doc = None
        try:
            self._validate_file_exists(source_path)
            doc = fitz.open(source_path)
            with open(target_path, "w", encoding="utf-8") as f:
                for page in doc:
                    f.write(page.get_text("text"))
                    f.write("\n\n---\n\n") # 分页符
            return ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=str(e))
        finally:
            if doc: doc.close()

    def pdf2jpg(self, source_path: str, **kwargs) -> ConversionResult:
        """将 PDF 光栅化为高清 JPG 图片组"""
        start_time = time.time()
        output_files = []
        doc = None
        try:
            self._validate_file_exists(source_path)
            doc = fitz.open(source_path)
            base_name = os.path.splitext(os.path.basename(source_path))[0]
            zoom = fitz.Matrix(2.0, 2.0) # 200% 缩放保证高清
            
            for page_num in range(len(doc)):
                target_path = self._build_target_path(source_path, ".jpg", suffix=f"_{page_num+1}")
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=zoom, alpha=False)
                pix.save(target_path)
                output_files.append(target_path)
                
            return ConversionResult(True, source_path, output_files, cost_time_ms=(time.time()-start_time)*1000)
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=str(e))
        finally:
            if doc: doc.close()

    def pdf_encrypt(self, source_path: str, **kwargs) -> ConversionResult:
        """使用 AES-256 为 PDF 添加密码保护"""
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".pdf", suffix="_encrypted")
        doc = None
        password = kwargs.get("password", "123456") # 默认测试密码
        try:
            self._validate_file_exists(source_path)
            doc = fitz.open(source_path)
            doc.save(target_path, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)
            return ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=str(e))
        finally:
            if doc: doc.close()
    def pdf2excel(self, source_path: str, **kwargs):
            """
            高阶功能：PDF 结构化表格提取
            使用 pdfplumber 进行表格线嗅探，并通过 pandas 转化为结构化 Excel
            """
            import time
            import pandas as pd
            import pdfplumber
            
            start_time = time.time()
            target_path = self._build_target_path(source_path, ".xlsx")
            
            try:
                self._validate_file_exists(source_path)
                
                # 使用 pandas 的 ExcelWriter 支持多 Sheet 写入
                with pd.ExcelWriter(target_path, engine='openpyxl') as writer:
                    with pdfplumber.open(source_path) as pdf:
                        table_count = 0
                        for page_num, page in enumerate(pdf.pages):
                            # 核心算法：嗅探当前页面的所有表格结构
                            tables = page.extract_tables()
                            for table in tables:
                                if not table: continue
                                table_count += 1
                                # 清洗数据并转换为 DataFrame
                                df = pd.DataFrame(table[1:], columns=table[0])
                                # 写入独立的 Sheet
                                df.to_excel(writer, sheet_name=f"Page{page_num+1}_Table{table_count}", index=False)
                                
                if table_count == 0:
                    return self.ConversionResult(False, source_path, [], error_message="未在文档中检测到任何结构化表格线")
                    
                return self.ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
                
            except Exception as e:
                return self.ConversionResult(False, source_path, [], error_message=f"表格解析引擎崩溃: {str(e)}")