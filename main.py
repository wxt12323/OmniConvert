# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : main.py
@Desc    : 系统的主启动入口，负责运行环境初始化、全局日志挂载与异常接管
"""

import sys
import logging
import platform
import traceback

def setup_environment():
    """
    初始化操作系统底层环境
    处理 Windows 平台下的 GUI 模糊问题，强制开启高 DPI 感知
    """
    if platform.system() == "Windows":
        try:
            import ctypes
            # 调用 Windows 底层 API 接管 DPI 缩放机制
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception as e:
            logging.warning(f"Windows DPI awareness setup failed: {e}")

def setup_global_logger() -> logging.Logger:
    """
    配置系统级日志记录器，输出标准化的调试与运行信息
    """
    logger = logging.getLogger("OmniConvert")
    logger.setLevel(logging.DEBUG)
    
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # 设定工业级日志格式
    formatter = logging.Formatter(
        fmt='[%(asctime)s] [%(levelname)s] [%(threadName)s] %(module)s.%(funcName)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    # 防止日志重复绑定
    if not logger.handlers:
        logger.addHandler(console_handler)
        
    return logger

def global_exception_handler(exc_type, exc_value, exc_traceback):
    """
    全局未捕获异常处理钩子
    防止由于未处理的底层崩溃导致系统直接闪退，确保崩溃现场被记录
    """
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
        
    logger = logging.getLogger("OmniConvert")
    logger.critical("未捕获的系统级异常:", exc_info=(exc_type, exc_value, exc_traceback))

def main():
    """系统主调度生命周期"""
    # 1. 注册全局异常捕获
    sys.excepthook = global_exception_handler
    
    # 2. 初始化日志
    logger = setup_global_logger()
    logger.info("OmniConvert Professional 启动序列初始化...")
    
    # 3. 适配底层环境
    setup_environment()
    
    logger.info("底层环境加载完毕，准备拉起图形用户界面 (GUI)...")
    
    try:
        # 延迟导入 GUI 模块，加快启动初期的环境配置速度
        from gui_main import OmniConvertGUI
        app = OmniConvertGUI()
        app.mainloop()
    except ImportError as ie:
        logger.critical(f"核心组件缺失，启动中断: {ie}")
        sys.exit(1)
    except Exception as e:
        logger.critical(f"UI 引擎拉起失败: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("系统安全退出，释放所有内存与句柄资源。")

if __name__ == "__main__":
    main()