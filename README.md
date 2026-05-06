# ✦ OmniConvert Professional ✦

<p align="center">
  <strong>全能文档格式工厂 | 本地安全容器中的高效数据转换流水线</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Platform-Windows-lightgrey.svg" alt="Platform">
  <img src="https://img.shields.io/badge/Version-1.0-orange.svg" alt="Version">
</p>

---

## 📖 项目简介

**OmniConvert Professional** 是一款基于 Python 的桌面端全能文档格式转换工具，采用现代化的 CustomTkinter GUI 框架构建，支持多种文档格式的高效互转，并集成了 AI 驱动的智能文档翻译功能。

### ✨ 核心特性

- 🏗️ **模块化引擎架构** - 每种转换功能独立封装，易于扩展和维护
- ⚡ **异步并发处理** - 基于线程池的多任务并行调度，不阻塞 UI
- 🔒 **本地数据安全** - 所有处理均在本地完成，无需上传文件到云端
- 🎨 **现代化 UI** - 采用 4x4 矩阵卡片布局，支持深色/浅色主题切换
- 🤖 **AI 智能翻译** - 集成大语言模型 API，支持 PDF/Word 文档翻译

---

## 🚀 功能矩阵

### 📄 文档转换

| 功能 | 输入格式 | 输出格式 | 引擎 |
|------|----------|----------|------|
| Word → PDF | `.doc`, `.docx` | `.pdf` | COM 接口 |
| PPT → PDF | `.ppt`, `.pptx` | `.pdf` | COM 接口 |
| Excel → PDF | `.xls`, `.xlsx` | `.pdf` | COM 接口 |
| HTML → PDF | `.html`, `.htm` | `.pdf` | pdfkit |
| TXT/MD → PDF | `.txt`, `.md` | `.pdf` | ReportLab |

### 📑 PDF 处理

| 功能 | 说明 | 引擎 |
|------|------|------|
| PDF → Word | 版面重构与结构提取 | pdf2docx |
| PDF → TXT | 纯文本流提取 | PyMuPDF |
| PDF → JPG | 高清光栅化（200% 缩放） | PyMuPDF |
| PDF → Excel | 表格线识别与单元格提取 | pdfplumber |
| 拆分 PDF | 按页面切割为独立文件 | PyMuPDF |
| 加密 PDF | AES-256 密码保护 | PyMuPDF |

### 🖼️ 图像处理

| 功能 | 说明 | 引擎 |
|------|------|------|
| 图像格式互转 | JPG/PNG/WebP/BMP | Pillow |
| SVG → PNG | 矢量图栅格化 | svglib + ReportLab |
| 图像压缩 | 智能降质与缩放 | Pillow |

### 🤖 AI 智能处理

| 功能 | 说明 | 引擎 |
|------|------|------|
| AI 文档翻译 (PDF) | 版面保持的原位重绘翻译 | LLM API + PyMuPDF |
| AI 文档翻译 (Word) | 段落级双语对照翻译 | LLM API + python-docx |

---

## 🏛️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      GUI 层 (gui_main.py)                    │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │ 工作台   │  │ 监控室   │  │ 主题切换 │  │ 关于    │        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│               异步调度中心 (dispatcher_thread.py)             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  AsyncDispatcher (单例模式)                          │    │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐   │    │
│  │  │Worker-1 │ │Worker-2 │ │Worker-3 │ │Worker-4 │   │    │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘   │    │
│  └─────────────────────────────────────────────────────┘    │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    引擎层 (Engine Layer)                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐         │
│  │ Office2Pdf   │ │ Pdf2Docx     │ │ Image        │         │
│  │ Engine       │ │ Engine       │ │ Engine       │         │
│  └──────────────┘ └──────────────┘ └──────────────┘         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐         │
│  │ PdfTools     │ │ Text         │ │ AI Translate │         │
│  │ Engine       │ │ Engine       │ │ Engine       │         │
│  └──────────────┘ └──────────────┘ └──────────────┘         │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   基础抽象层 (base_engine.py)                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  BaseEngine (ABC) + ConversionResult (DataClass)    │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📦 安装指南

### 环境要求

- **操作系统**: Windows 10/11（部分功能依赖 COM 接口）
- **Python**: 3.8 或更高版本
- **Microsoft Office**: 需要安装 Word/PPT/Excel（用于 Office 转 PDF）

### 安装步骤

1. **克隆仓库**

```bash
git clone https://github.com/your-username/OmniConvert.git
cd OmniConvert
```

2. **创建虚拟环境（推荐）**

```bash
python -m venv venv
venv\Scripts\activate
```

3. **安装依赖**

```bash
pip install -r requirements.txt
```

4. **配置 AI 功能（可选）**

如需使用 AI 翻译功能，请设置环境变量：

```bash
set LLM_API_KEY=your_api_key_here
```

或在 `engine_ai.py` 中修改默认配置。

5. **运行程序**

```bash
python main.py
```

---

## 📁 项目结构

```
OmniConvert/
├── main.py                 # 系统入口，环境初始化与异常处理
├── gui_main.py             # 核心 GUI 界面（4x4 矩阵布局）
├── base_engine.py          # 引擎抽象基类与数据模型
├── dispatcher_thread.py    # 异步任务调度中心（单例线程池）
├── engine_office2pdf.py    # Office → PDF 引擎（COM 接口）
├── engine_pdf2docx.py      # PDF → Word 引擎
├── engine_image.py         # 图像处理引擎
├── engine_pdf_tools.py     # PDF 工具引擎（拆分/提取/加密）
├── engine_text.py          # 文本渲染引擎
├── engine_ai.py            # AI 文档翻译引擎
├── requirements.txt        # Python 依赖清单
├── README.md               # 项目说明文档
├── LICENSE                 # 开源许可证
└── docs/
    └── ARCHITECTURE.md     # 架构设计文档
```

---

## 🎯 使用说明

### 基本操作

1. **启动程序** - 运行 `python main.py` 打开主界面
2. **选择功能** - 在工作台的 4x4 矩阵中点击对应的功能卡片
3. **选择文件** - 在弹出的文件对话框中选择要处理的文件
4. **查看进度** - 切换到监控室查看任务处理进度
5. **定位输出** - 任务完成后点击 📂 按钮定位输出文件

### 输出目录

所有转换后的文件默认保存在：

```
%USERPROFILE%\OmniConvert_Workspace\
```

### 主题切换

点击侧边栏的 🌓 按钮可在深色/浅色主题之间切换。

---

## 🔧 技术栈

| 类别 | 技术 |
|------|------|
| GUI 框架 | CustomTkinter |
| PDF 处理 | PyMuPDF, pdf2docx, pdfplumber |
| Office 自动化 | comtypes (COM 接口) |
| 图像处理 | Pillow, svglib, ReportLab |
| AI 集成 | requests (LLM API 调用) |
| 数据处理 | pandas, openpyxl |
| HTML 转 PDF | pdfkit (wkhtmltopdf) |

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) - 现代化 Tkinter UI 框架
- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) - 高性能 PDF 处理库
- [pdf2docx](https://github.com/dothinking/pdf2docx) - PDF 转 Word 转换器
- [Pillow](https://python-pillow.org/) - Python 图像处理库

---

<p align="center">
  <strong>✦ OmniConvert Professional - 打破格式壁垒，释放数据潜能 ✦</strong>
</p>
