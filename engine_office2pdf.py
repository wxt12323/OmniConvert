# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : engine_office2pdf.py
@Desc    : 基于 COM 接口的 Office 文档高保真 PDF 渲染引擎
"""

import os
import time
import pythoncom
import comtypes.client
import logging
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class Office2PdfEngine(BaseEngine):
    """
    Office (Word/PPT/Excel) 到 PDF 的转换派生类
    严格接管 COM 对象的生命周期，防止内存泄漏
    """

    def __init__(self, output_dir: str):
        super().__init__(output_dir)
        # 定义 Microsoft Office 导出 PDF 的标准枚举值
        self.EXPORT_FORMAT_PDF_WORD = 17
        self.EXPORT_FORMAT_PDF_PPT = 32

    def word2pdf(self, source_path: str, **kwargs) -> ConversionResult:
        """执行 Word 文档 (.doc, .docx) 到 PDF 的转换"""
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".pdf")
        
        # 必须显式初始化当前线程的 COM 库
        pythoncom.CoInitialize()
        word_app = None
        
        try:
            self._validate_file_exists(source_path)
            # 采用晚绑定机制 (Late Binding) 启动 Word 进程
            word_app = comtypes.client.CreateObject('Word.Application')
            word_app.Visible = False  # 强制后台静默运行
            word_app.DisplayAlerts = 0 # 禁用所有弹窗警告
            
            doc = word_app.Documents.Open(os.path.abspath(source_path), ReadOnly=True)
            doc.SaveAs(os.path.abspath(target_path), FileFormat=self.EXPORT_FORMAT_PDF_WORD)
            doc.Close()
            
            cost_ms = (time.time() - start_time) * 1000
            logger.info(f"word2pdf 渲染完成, 耗时: {cost_ms:.2f}ms")
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            error_msg = f"Word 底层渲染引擎崩溃: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ConversionResult(False, source_path, [], error_message=error_msg)
            
        finally:
            # 确保即使抛出异常，COM 进程和线程环境也能被安全回收
            if word_app:
                try:
                    word_app.Quit()
                except Exception:
                    pass
            pythoncom.CoUninitialize()

    def ppt2pdf(self, source_path: str, **kwargs) -> ConversionResult:
            """执行 Powerpoint 文档 (.ppt, .pptx) 到 PDF 的转换"""
            start_time = time.time()
            target_path = self._build_target_path(source_path, ".pdf")
            
            pythoncom.CoInitialize()
            ppt_app = None
            
            try:
                self._validate_file_exists(source_path)
                ppt_app = comtypes.client.CreateObject('Powerpoint.Application')
                
                # 以只读、无窗口、无形状模式打开，最大程度避免弹窗卡死
                presentation = ppt_app.Presentations.Open(os.path.abspath(source_path), ReadOnly=1, Untitled=0, WithWindow=0)
                
                # 【核心修复】：放弃 SaveAs，改用专用的 ExportAsFixedFormat
                # 参数 2 代表 ppFixedFormatTypePDF
                presentation.ExportAsFixedFormat(os.path.abspath(target_path), 2)
                presentation.Close()
                
                cost_ms = (time.time() - start_time) * 1000
                logger.info(f"ppt2pdf 渲染完成, 耗时: {cost_ms:.2f}ms")
                return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
                
            except Exception as e:
                error_msg = f"PPT 底层渲染引擎崩溃: {str(e)}"
                logger.error(error_msg, exc_info=True)
                return ConversionResult(False, source_path, [], error_message=error_msg)
                
            finally:
                if ppt_app:
                    try:
                        ppt_app.Quit()
                    except Exception:
                        pass
                pythoncom.CoUninitialize()
    def excel2pdf(self, source_path: str, **kwargs) -> ConversionResult:
            """执行 Excel 电子表格 (.xls, .xlsx) 到 PDF 的转换"""
            start_time = time.time()
            target_path = self._build_target_path(source_path, ".pdf")
            pythoncom.CoInitialize()
            app = None
            try:
                self._validate_file_exists(source_path)
                app = comtypes.client.CreateObject('Excel.Application')
                app.Visible = False
                app.DisplayAlerts = False
                
                # 打开工作簿并导出为 PDF
                wb = app.Workbooks.Open(os.path.abspath(source_path), ReadOnly=True)
                wb.ExportAsFixedFormat(self.XL_EXPORT_FORMAT_PDF, os.path.abspath(target_path))
                wb.Close(SaveChanges=False)
                
                cost_ms = (time.time() - start_time) * 1000
                logger.info(f"excel2pdf 渲染完成, 耗时: {cost_ms:.2f}ms")
                return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            except Exception as e:
                logger.error(f"Excel 引擎异常: {e}")
                return ConversionResult(False, source_path, [], error_message=str(e))
            finally:
                if app: app.Quit()
                pythoncom.CoUninitialize()
    def html2pdf(self, source_path: str, **kwargs):
        """
        网页快照引擎：解析 HTML/CSS DOM 树并渲染为标准 A4 PDF
        """
        import time
        import pdfkit
        
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".pdf")
        
        try:
            self._validate_file_exists(source_path)
            # 设定通用渲染参数，禁止外部链接防止卡死，设置 A4 纸张
            options = {
                'page-size': 'A4',
                'margin-top': '15mm',
                'margin-right': '15mm',
                'margin-bottom': '15mm',
                'margin-left': '15mm',
                'encoding': "UTF-8",
                'disable-external-links': '',
                'enable-local-file-access': ''
            }
            
            # 调用底层 WebKit 内核执行渲染
            pdfkit.from_file(source_path, target_path, options=options)
            
            return self.ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
        except OSError as oe:
             return self.ConversionResult(False, source_path, [], error_message="底层 WebKit 引擎未安装，请配置 wkhtmltopdf 环境")
        except Exception as e:
            return self.ConversionResult(False, source_path, [], error_message=f"HTML 渲染失败: {str(e)}")