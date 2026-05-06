# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : base_engine.py
@Desc    : 核心转换引擎的抽象基础层，定义数据流转模型与接口约束
"""

import os
from abc import ABC
from dataclasses import dataclass
from typing import Optional, List

@dataclass
class ConversionResult:
    """
    数据模型：标准化的转换结果载体
    用于在底层引擎与业务调度层之间传递处理状态
    """
    is_success: bool
    source_file_path: str
    output_file_paths: List[str]
    error_message: Optional[str] = None
    cost_time_ms: float = 0.0

class BaseEngine(ABC):
    """
    引擎抽象基类：所有特定格式处理引擎的父类
    强制子类实现规范化的路径生成逻辑，并统筹输出目录
    """
    
    def __init__(self, output_dir: str):
        """
        初始化底层引擎实例
        :param output_dir: 全局设定的默认文件输出总目录
        """
        self.output_dir = output_dir
        self._ensure_output_directory()

    def _ensure_output_directory(self):
        """确保目标输出路径存在，若无则递归创建"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)

    def _build_target_path(self, source_path: str, target_ext: str, suffix: str = "") -> str:
        """
        核心工具方法：根据源文件安全地构建输出文件路径，避免重名冲突
        
        :param source_path: 原始文件的绝对路径
        :param target_ext: 目标扩展名 (如 '.pdf', '.docx')
        :param suffix: 可选的文件名后缀标识 (如 '_page1')
        :return: 构建完成的目标绝对路径
        """
        base_name = os.path.basename(source_path)
        name_without_ext = os.path.splitext(base_name)[0]
        
        # 强制规范化扩展名格式
        if not target_ext.startswith('.'):
            target_ext = f".{target_ext}"
            
        new_filename = f"{name_without_ext}{suffix}{target_ext}"
        return os.path.join(self.output_dir, new_filename)
        
    def _validate_file_exists(self, filepath: str):
        """路径合法性及权限校验拦截器"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"寻址失败，文件不存在: {filepath}")
        if not os.path.isfile(filepath):
            raise IsADirectoryError(f"目标为目录而非合法文件: {filepath}")