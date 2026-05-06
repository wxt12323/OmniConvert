# OmniConvert Professional - 架构设计文档

## 1. 系统概述

OmniConvert Professional 采用经典的分层架构设计，将系统划分为四个核心层次：

```
┌─────────────────────────────────────────┐
│           表示层 (Presentation)          │
│              gui_main.py                │
├─────────────────────────────────────────┤
│           调度层 (Dispatcher)            │
│          dispatcher_thread.py           │
├─────────────────────────────────────────┤
│           引擎层 (Engine)               │
│  engine_office2pdf.py  engine_pdf2docx  │
│  engine_image.py       engine_pdf_tools │
│  engine_text.py        engine_ai.py     │
├─────────────────────────────────────────┤
│           基础层 (Foundation)            │
│             base_engine.py              │
└─────────────────────────────────────────┘
```

## 2. 核心设计模式

### 2.1 单例模式 (Singleton)

[`AsyncDispatcher`](dispatcher_thread.py:33) 采用单例模式，确保全局唯一的任务调度队列：

```python
class AsyncDispatcher:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super().__new__(cls)
        return cls._instance
```

### 2.2 模板方法模式 (Template Method)

[`BaseEngine`](base_engine.py:25) 定义了抽象基类，所有具体引擎继承并实现特定的转换逻辑：

- [`_build_target_path()`](base_engine.py:44) - 统一的输出路径构建
- [`_validate_file_exists()`](base_engine.py:63) - 统一的文件校验
- [`_ensure_output_directory()`](base_engine.py:39) - 统一的目录管理

### 2.3 生产者-消费者模式

[`AsyncDispatcher`](dispatcher_thread.py:33) 内部实现了经典的生产者-消费者架构：

- **生产者**: GUI 层通过 [`submit()`](dispatcher_thread.py:76) 提交任务
- **消费者**: Worker 线程通过 [`_worker_loop()`](dispatcher_thread.py:84) 消费任务
- **通信**: 使用 [`queue.Queue`](dispatcher_thread.py:52) 实现线程安全的任务传递

### 2.4 观察者模式 (Observer)

通过回调钩子实现异步事件通知：

```python
self.hook_on_start: Callable[[str], None] = None
self.hook_on_complete: Callable[[str, bool, str], None] = None
```

## 3. 数据模型

### 3.1 ConversionResult

[`ConversionResult`](base_engine.py:14) 是标准化的转换结果载体：

| 字段 | 类型 | 说明 |
|------|------|------|
| `is_success` | `bool` | 转换是否成功 |
| `source_file_path` | `str` | 源文件路径 |
| `output_file_paths` | `List[str]` | 输出文件路径列表 |
| `error_message` | `Optional[str]` | 错误信息 |
| `cost_time_ms` | `float` | 处理耗时（毫秒） |

### 3.2 TaskContext

[`TaskContext`](dispatcher_thread.py:17) 封装任务生命周期元数据：

| 字段 | 类型 | 说明 |
|------|------|------|
| `task_id` | `str` | 任务唯一标识 |
| `source_path` | `str` | 源文件路径 |
| `engine_method` | `Callable` | 绑定的引擎处理函数 |
| `state` | `str` | 任务状态: PENDING → RUNNING → SUCCESS/FAILED |
| `progress_percent` | `float` | 进度百分比 |

## 4. 引擎职责矩阵

| 引擎 | 文件 | 核心依赖 | 功能 |
|------|------|----------|------|
| [`Office2PdfEngine`](engine_office2pdf.py:17) | engine_office2pdf.py | comtypes | Office 文档转 PDF |
| [`Pdf2DocxEngine`](engine_pdf2docx.py:16) | engine_pdf2docx.py | pdf2docx | PDF 转 Word |
| [`ImageEngine`](engine_image.py:18) | engine_image.py | Pillow, svglib | 图像格式转换 |
| [`PdfToolsEngine`](engine_pdf_tools.py:17) | engine_pdf_tools.py | PyMuPDF | PDF 拆分/提取/加密 |
| [`TextEngine`](engine_text.py:17) | engine_text.py | ReportLab | 文本转 PDF |
| [`AITranslateEngine`](engine_ai.py:29) | engine_ai.py | requests, PyMuPDF | AI 文档翻译 |

## 5. 线程模型

```
Main Thread (GUI)
    │
    ├── AsyncDispatcher (Singleton)
    │       ├── WorkerCore-1 (daemon)
    │       ├── WorkerCore-2 (daemon)
    │       ├── WorkerCore-3 (daemon)
    │       └── WorkerCore-4 (daemon)
    │
    └── UI Event Loop (mainloop)
```

- GUI 线程通过 `self.after()` 安全地接收来自 Worker 线程的状态更新
- Worker 线程设置为 daemon，随主程序退出自动终止
- COM 对象在每个 Worker 线程中独立初始化和释放

## 6. 错误处理策略

1. **全局异常钩子**: [`global_exception_handler()`](main.py:49) 捕获未处理异常
2. **引擎级容错**: 每个引擎方法内部 try-except，返回标准化的失败结果
3. **AI 网络重试**: [`_call_llm_api_with_retry()`](engine_ai.py:58) 实现指数退避重试
4. **COM 生命周期保护**: finally 块确保 COM 对象和线程环境被安全释放
