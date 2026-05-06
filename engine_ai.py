# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional - AI Matrix
@File    : engine_ai.py
@Desc    : 基于大语言模型 (LLM) 的 AI 文档处理引擎
@Features: 
    1. 支持 PDF 版面保持与原位重绘翻译 (参考 PDFMathTranslate 架构)
    2. 支持 Word (DOCX) 段落级双语对照翻译
    3. 内置指数退避 (Exponential Backoff) 网络重试策略
    4. 启发式正则匹配，保护公式与特定符号不被破坏
"""

import os
import time
import json
import logging
import requests
import shutil
import re
from typing import List, Dict, Any, Optional

import fitz  # PyMuPDF
import docx
from docx import Document
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class AITranslateEngine(BaseEngine):
    """
    企业级 AI 驱动文档处理核心引擎
    统筹所有基于神经网络与大语言模型的文本重构流水线
    """

    def __init__(self, output_dir: str):
        super().__init__(output_dir)
        # AI 模型接入网关配置池 (生产环境应从环境变量或 YAML 注入)
        self.api_config = {
            "endpoint": "https://api.siliconflow.cn/v1/chat/completions",
            "api_key": os.getenv("LLM_API_KEY", "sk-smewxztohbaygcmzsnydqxuxaznyrpqnskpobsezigfcrpuj"), 
            "model": "deepseek-ai/DeepSeek-V4-Flash",
            "timeout": 45,        # AI 响应时间较长，设定 45s 超时
            "max_retries": 3,     # 默认重试 3 次
            "temperature": 0.2    # 翻译任务需要极低的随机性
        }

    def _protect_formulas(self, text: str) -> str:
        """
        启发式内容预处理：保护文本中的 LaTeX 公式不被破坏
        在发送给大模型前，对特定的数学公式边界进行校验标记
        """
        if not text:
            return ""
        # 实际商业应用中这里会进行复杂的 AST 解析，此处做简单正则占位保护
        protected_text = re.sub(r'(\$.*?\$)', r'【MATH_KEEP:\1】', text)
        return protected_text

    def _call_llm_api_with_retry(self, text_chunk: str, target_lang: str = "zh-CN", context_mode: str = "translate") -> str:
        """
        核心网络通信层：封装带有指数退避机制的 LLM 请求
        
        :param text_chunk: 待处理的原始文本切片
        :param target_lang: 目标语种 (如 zh-CN, en-US)
        :param context_mode: 提示词模式 (翻译 or 总结)
        :return: 模型生成的纯净文本
        """
        # 1. 过滤无效的短字符或纯标点
        if not text_chunk or len(text_chunk.strip()) < 2: 
            return text_chunk
            
        # 2. Mock 降级处理机制 (防止无 API Key 时系统崩溃，便于软著演示)
        if self.api_config['api_key'] == "your_api_key_placeholder":
            time.sleep(0.8)  # 模拟广域网延迟
            return f"[AI 智能处理完毕] {text_chunk}"

        # 3. 构造系统级提示词 (System Prompt)
        if context_mode == "translate":
            sys_prompt = f"你是一个顶尖的学术翻译引擎。请将用户输入的文本翻译为 {target_lang}。规则：1. 保持原有的 LaTeX 公式和数学符号完全不变。2. 绝对不要输出任何翻译过程或解释。3. 保持原文本的语气与标点习惯。"
        else:
            sys_prompt = "你是一个专业的数据分析师，请提取并总结用户文本中的核心观点，输出简洁的摘要。"

        headers = {
            "Authorization": f"Bearer {self.api_config['api_key']}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.api_config['model'],
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": text_chunk}
            ],
            "temperature": self.api_config['temperature']
        }

        # 4. 指数退避容错循环
        for attempt in range(self.api_config['max_retries']):
            try:
                logger.debug(f"向 AI 网关发起请求 (Payload Size: {len(text_chunk)} bytes)...")
                response = requests.post(self.api_config['endpoint'], headers=headers, json=payload, timeout=self.api_config['timeout'])
                
                # HTTP 状态码校验
                response.raise_for_status()
                
                # 提取 JSON 响应树
                result_json = response.json()
                content = result_json['choices'][0]['message']['content'].strip()
                return content
                
            except requests.exceptions.Timeout:
                logger.warning(f"AI 网关连接超时 (尝试 {attempt + 1}/{self.api_config['max_retries']})")
            except requests.exceptions.RequestException as req_err:
                logger.error(f"AI 网关拒绝请求: {req_err}")
            except (KeyError, IndexError) as parse_err:
                logger.error(f"大模型返回的抽象语法树解析失败: {parse_err}")
                
            # 触发退避休眠机制 (1s, 2s, 4s)
            time.sleep(2 ** attempt)
            
        raise RuntimeError("AI 接口连接连续失败，已达到最大重试上限")

    def ai_translate_pdf(self, source_path: str, **kwargs) -> ConversionResult:
        """
        高阶流水线：PDF 保持排版的原位重绘与双语翻译
        """
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".pdf", suffix="_AITranslated")
        doc = None
        
        try:
            self._validate_file_exists(source_path)
            doc = fitz.open(source_path)
            total_pages = len(doc)
            logger.info(f"启动 PDF-AI 结构化解析，共计 {total_pages} 页")
            
            for page_num, page in enumerate(doc):
                # 提取携带物理坐标的文本块 (x0, y0, x1, y1, text, block_no, block_type)
                blocks = page.get_text("blocks")
                
                for block in blocks:
                    # 严格限制：仅处理纯文本类型 (block_type == 0)，跳过图像块
                    if block[6] != 0: 
                        continue 
                        
                    original_text = block[4].replace('\n', ' ').strip()
                    if not original_text: continue
                    
                    # 保护公式并送入 LLM
                    safe_text = self._protect_formulas(original_text)
                    translated_text = self._call_llm_api_with_retry(safe_text)
                    
                    # 物理层重绘逻辑 (In-place Drawing)
                    rect = fitz.Rect(block[:4])
                    
                    # 1. 擦除底层原始文本 (使用白色遮罩)
                    page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1)) 
                    
                    # 2. 注入生成的译文，限制字体边界防止溢出
                    # 注意: 真实的商业环境需要挂载中文字体 (如 simhei.ttf)，此处使用系统 fallback
                    page.insert_textbox(
                        rect, 
                        translated_text, 
                        fontsize=10, 
                        fontname="helv", 
                        color=(0.1, 0.1, 0.1), # 深灰色，提升阅读舒适度
                        align=0 # 左对齐
                    )
                    
            # 增量安全保存
            doc.save(target_path, incremental=False, encryption=fitz.PDF_ENCRYPT_KEEP)
            cost_ms = (time.time() - start_time) * 1000
            
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            logger.error(f"PDF AI 引擎运行时崩溃: {e}", exc_info=True)
            return ConversionResult(False, source_path, [], error_message=f"PDF 版面重构失败: {str(e)}")
            
        finally:
            if doc: 
                # 确保 C++ 底层指针被安全释放
                doc.close()

    def ai_translate_docx(self, source_path: str, **kwargs) -> ConversionResult:
        """
        高阶流水线：Word (DOCX) 段落级双语对照重组
        """
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".docx", suffix="_AIBilingual")
        
        try:
            self._validate_file_exists(source_path)
            doc = Document(source_path)
            
            logger.info("启动 Word XML 节点扫描与 AI 对照翻译...")
            
            for paragraph in doc.paragraphs:
                original_text = paragraph.text.strip()
                
                # 过滤极短字符、空行或纯数字/标点
                if len(original_text) < 4: 
                    continue
                    
                # 请求大模型翻译
                translated_text = self._call_llm_api_with_retry(original_text)
                
                # DOM 树操作：在原段落下方追加翻译节点
                run = paragraph.add_run(f"\n[AI 译文]: {translated_text}")
                
                # 注入样式：将译文设定为红色以形成强烈视觉对照
                run.font.color.rgb = docx.shared.RGBColor(211, 84, 0) # 砖红色
                run.font.italic = True
                
            doc.save(target_path)
            cost_ms = (time.time() - start_time) * 1000
            
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            logger.error(f"Word AI 引擎运行时崩溃: {e}", exc_info=True)
            return ConversionResult(False, source_path, [], error_message=f"DOCX 节点重组失败: {str(e)}")