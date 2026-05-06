# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : dispatcher_thread.py
@Desc    : 全局异步任务调度中心，负责线程池管理、任务排队机制与事件回调
"""

import threading
import queue
import time
import logging
from typing import Callable, Dict, Any
from base_engine import ConversionResult

logger = logging.getLogger("OmniConvert")

class TaskContext:
    """
    任务上下文实体类
    封装了单个转换任务在整个生命周期中的所有元数据与状态指针
    """
    def __init__(self, task_id: str, source_path: str, engine_method: Callable, **kwargs):
        self.task_id = task_id
        self.source_path = source_path
        self.engine_method = engine_method  # 绑定的具体处理函数指针 (如 word2pdf)
        self.kwargs = kwargs
        
        # 任务状态机枚举: PENDING -> RUNNING -> SUCCESS / FAILED
        self.state = "PENDING"
        self.progress_percent = 0.0
        self.create_time = time.time()

class AsyncDispatcher:
    """
    异步并发分发器 (采用 Singleton 单例模式)
    保障全局唯一的任务队列，统一接管 CPU 密集型调用
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super(AsyncDispatcher, cls).__new__(cls)
        return cls._instance

    def __init__(self, worker_count: int = 4):
        # 确保单例模式下不被重复初始化
        if getattr(self, '_initialized', False):
            return
            
        self.task_queue = queue.Queue()
        self.registry: Dict[str, TaskContext] = {}
        
        self.worker_count = worker_count
        self.is_running = True
        
        # 注册对 GUI 层的异步回调钩子 (Hooks)
        self.hook_on_start: Callable[[str], None] = None
        self.hook_on_complete: Callable[[str, bool, str], None] = None
        
        self._bootstrap_workers()
        self._initialized = True
        logger.info(f"AsyncDispatcher 守护线程池构建完成，并发数: {self.worker_count}")

    def _bootstrap_workers(self):
        """拉起内部消费者线程组"""
        for i in range(self.worker_count):
            t = threading.Thread(
                target=self._worker_loop, 
                daemon=True, 
                name=f"WorkerCore-{i+1}"
            )
            t.start()

    def submit(self, task: TaskContext):
        """
        生产者接口：向调度总线提交新任务
        """
        self.registry[task.task_id] = task
        self.task_queue.put(task)
        logger.debug(f"任务已被装载至调度队列: {task.task_id}")

    def _worker_loop(self):
            """消费者事件循环：不断的获取上下文并触发引擎运算"""
            while self.is_running:
                try:
                    # 使用阻塞等待并设置 timeout
                    task: TaskContext = self.task_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                # 状态转移：运行中
                task.state = "RUNNING"
                if self.hook_on_start:
                    self.hook_on_start(task.task_id)

                try:
                    logger.debug(f"[{threading.current_thread().name}] 接管任务: {task.task_id}")
                    result: ConversionResult = task.engine_method(task.source_path, **task.kwargs)
                    
                    if result.is_success:
                        task.state = "SUCCESS"
                        task.progress_percent = 100.0
                        msg = f"完成 ({result.cost_time_ms/1000:.2f}s)"
                        # 提取成功后的文件路径
                        output_path = result.output_file_paths[0] if result.output_file_paths else None 
                    else:
                        task.state = "FAILED"
                        msg = result.error_message or "未知致命错误"
                        output_path = None
                        
                    # 触发完成事件回调
                    if self.hook_on_complete:
                        self.hook_on_complete(task.task_id, result.is_success, msg, output_path)
                        
                except Exception as e:
                    task.state = "FAILED"
                    error_msg = f"调度器层面发生越界异常: {str(e)}"
                    logger.error(f"Task {task.task_id} 崩溃: {error_msg}", exc_info=True)
                    
                    # 触发完成事件回调 
                    if self.hook_on_complete:
                        self.hook_on_complete(task.task_id, False, error_msg, None)
                finally:
                    # 通知队列当前 task 生命周期已结束
                    self.task_queue.task_done()
    def graceful_shutdown(self):
        """执行优雅停机，释放所有 Worker 线程"""
        logger.info("接收到终止信号，调度器正在执行安全停机序列...")
        self.is_running = False