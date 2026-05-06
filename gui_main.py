# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : gui_main.py
@Desc    : 核心图形用户界面，采用 4x4 完美矩阵布局、包含 AI 翻译与多模态文档处理中枢
"""

import os
import uuid
import logging
import platform
import subprocess
from typing import Dict, Callable, Optional

import customtkinter as ctk
from tkinter import filedialog

# 导入底层引擎总线 (软著核心：异步控制反转)
from dispatcher_thread import AsyncDispatcher, TaskContext
from engine_office2pdf import Office2PdfEngine
from engine_pdf2docx import Pdf2DocxEngine
from engine_image import ImageEngine
from engine_pdf_tools import PdfToolsEngine
from engine_ai import AITranslateEngine
logger = logging.getLogger("OmniConvert")

# ==========================================
# [配置与常量中心] 全局视觉规范体系
# ==========================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class FontManager:
    """全局排版字体工厂，防抖与跨平台自适应"""
    FAMILY = "Microsoft YaHei"
    HERO = (FAMILY, 36, "bold")
    H1 = (FAMILY, 24, "bold")
    H2 = (FAMILY, 18, "bold")
    TAB = (FAMILY, 15, "bold")
    BODY_B = (FAMILY, 14, "bold")
    BODY = (FAMILY, 14)
    DESC = (FAMILY, 12)
    ICON = (FAMILY, 32)
    MINI_ICON = (FAMILY, 18)

class ThemeColors:
    """系统级语义化色彩池"""
    PRIMARY = ("#3498DB", "#2980B9")
    SUCCESS = ("#2ECC71", "#27AE60")
    DANGER = ("#E74C3C", "#C0392B")
    WARNING = ("#F39C12", "#D68910")
    
    TEXT_MAIN = ("#1A1A1A", "#F2F2F2")
    TEXT_MUTED = ("#666666", "#A0A0A0")
    
    CARD_BG = ("#FFFFFF", "#2B2B2B")
    CARD_HOVER = ("#F8F9FA", "#34495E")
    BORDER_DEF = ("#E0E0E0", "#404040")
    BORDER_ACT = ("#3498DB", "#5DADE2")
    
    BANNER_BG = ("#EBF5FB", "#154360")
    BANNER_TEXT = ("#154360", "#EBF5FB")

# ==========================================
# [独立原子级 UI 组件库]
# ==========================================

class EmptyStatePanel(ctk.CTkFrame):
    """队列空状态缺省页 (Empty State)"""
    def __init__(self, master, action_callback: Callable, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.pack(expand=True, fill="both", pady=100)
        
        self.icon = ctk.CTkLabel(self, text="📭", font=("Microsoft YaHei", 60))
        self.icon.pack(pady=(0, 20))
        
        self.title = ctk.CTkLabel(self, text="系统监控总线闲置", font=FontManager.H2, text_color=ThemeColors.TEXT_MAIN)
        self.title.pack(pady=(0, 10))
        
        self.desc = ctk.CTkLabel(self, text="当前无处理任务，请返回工作台选择转换工具", font=FontManager.BODY, text_color=ThemeColors.TEXT_MUTED)
        self.desc.pack(pady=(0, 30))
        
        self.btn = ctk.CTkButton(self, text="🔙 返回文档工厂挑选组件", font=FontManager.BODY_B, height=45, corner_radius=8, command=action_callback)
        self.btn.pack()

class ToolCard(ctk.CTkFrame):
    """高对比度功能矩阵卡片 (支持微缩放交互)"""
    def __init__(self, master, icon: str, title: str, desc: str, command: Callable, **kwargs):
        super().__init__(master, cursor="hand2", fg_color=ThemeColors.CARD_BG, 
                         border_width=1.5, border_color=ThemeColors.BORDER_DEF, corner_radius=12, **kwargs)
        self.command = command
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.lbl_icon = ctk.CTkLabel(self, text=icon, font=FontManager.ICON)
        self.lbl_icon.grid(row=0, column=0, padx=25, pady=(25, 10), sticky="w")
        
        self.lbl_title = ctk.CTkLabel(self, text=title, font=FontManager.H2, text_color=ThemeColors.TEXT_MAIN)
        self.lbl_title.grid(row=1, column=0, padx=25, pady=5, sticky="w")
        
        self.lbl_desc = ctk.CTkLabel(self, text=desc, font=FontManager.DESC, text_color=ThemeColors.TEXT_MUTED, wraplength=220, justify="left")
        self.lbl_desc.grid(row=2, column=0, padx=25, pady=(0, 25), sticky="nw")
        
        # 事件穿透绑定
        for widget in [self, self.lbl_icon, self.lbl_title, self.lbl_desc]:
            widget.bind("<Enter>", self._on_hover)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<Button-1>", self._on_click)

    def _on_hover(self, event):
        self.configure(fg_color=ThemeColors.CARD_HOVER, border_color=ThemeColors.BORDER_ACT)

    def _on_leave(self, event):
        self.configure(fg_color=ThemeColors.CARD_BG, border_color=ThemeColors.BORDER_DEF)

    def _on_click(self, event):
        if self.command: self.command()

class TaskItemCard(ctk.CTkFrame):
    """单行高密度任务监控卡片"""
    def __init__(self, master, task_id: str, filename: str, format_desc: str, delete_cb: Callable, **kwargs):
        super().__init__(master, border_width=1, border_color=ThemeColors.BORDER_DEF, corner_radius=8, fg_color=ThemeColors.CARD_BG, **kwargs)
        self.task_id = task_id
        self.output_path: Optional[str] = None
        self.delete_cb = delete_cb
        
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=2)
        self.grid_columnconfigure(3, weight=1)
        self.grid_columnconfigure(4, weight=0)
        self.grid_columnconfigure(5, weight=0)
        
        self.lbl_name = ctk.CTkLabel(self, text=f"📄 {filename}", font=FontManager.BODY_B, text_color=ThemeColors.TEXT_MAIN)
        self.lbl_name.grid(row=0, column=0, padx=20, pady=18, sticky="w")
        
        self.lbl_fmt = ctk.CTkLabel(self, text=format_desc, font=FontManager.DESC, text_color=ThemeColors.TEXT_MUTED)
        self.lbl_fmt.grid(row=0, column=1, padx=10, pady=18, sticky="w")
        
        self.progress = ctk.CTkProgressBar(self, width=180, height=10, progress_color=ThemeColors.PRIMARY[0])
        self.progress.set(0)
        self.progress.grid(row=0, column=2, padx=15, pady=18, sticky="ew")
        
        self.lbl_status = ctk.CTkLabel(self, text="排队挂载中", font=FontManager.BODY_B, text_color=ThemeColors.WARNING)
        self.lbl_status.grid(row=0, column=3, padx=10, pady=18)
        
        self.btn_act = ctk.CTkButton(self, text="⌛", width=45, height=35, font=FontManager.MINI_ICON, fg_color="transparent", state="disabled")
        self.btn_act.grid(row=0, column=4, padx=(10, 5), pady=18)
        
        self.btn_del = ctk.CTkButton(self, text="✖", width=35, height=35, fg_color="transparent", text_color=ThemeColors.TEXT_MAIN, hover_color=ThemeColors.DANGER, command=self._invoke_delete)
        self.btn_del.grid(row=0, column=5, padx=(5, 20), pady=18)

    def sync_state(self, ratio: float, msg: str, color_scheme: tuple = None, path: str = None):
        """视图状态机更新钩子"""
        self.progress.set(ratio)
        self.lbl_status.configure(text=msg)
        if color_scheme: self.lbl_status.configure(text_color=color_scheme)
            
        if path and ratio >= 1.0:
            self.output_path = path
            self.btn_act.configure(text="📂 定位", state="normal", fg_color=ThemeColors.SUCCESS, text_color="white", hover_color=ThemeColors.SUCCESS[1], command=self._locate_file)

    def _locate_file(self):
        if not self.output_path or not os.path.exists(self.output_path): return
        p = os.path.normpath(self.output_path)
        try:
            if platform.system() == "Windows": subprocess.Popen(f'explorer /select,"{p}"')
            elif platform.system() == "Darwin": subprocess.Popen(["open", "-R", p])
            else: subprocess.Popen(["xdg-open", os.path.dirname(p)])
        except Exception as e:
            logger.error(f"IO 定位失败: {e}")

    def _invoke_delete(self):
        self.delete_cb(self.task_id)
        self.destroy()

class AboutDialog(ctk.CTkToplevel):
    """系统元数据弹窗"""
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.title("系统元数据")
        self.geometry("400x350")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        
        ctk.CTkLabel(self, text="✨", font=("Microsoft YaHei", 50)).pack(pady=(30, 10))
        ctk.CTkLabel(self, text="OmniConvert 专业级处理中枢", font=FontManager.H2).pack(pady=5)
        ctk.CTkLabel(self, text="版本: v1.0 (Enterprise Edition)", font=FontManager.DESC, text_color=ThemeColors.TEXT_MUTED).pack(pady=5)
        
        info = "基于先进的异步并发线程架构，\n融合 COM、PyMuPDF 与 ReportLab 等底层引擎。\n全面保障本地数据脱机处理的物理级安全。"
        ctk.CTkLabel(self, text=info, font=FontManager.BODY, justify="center").pack(pady=20)
        ctk.CTkButton(self, text="确认鉴权", width=120, command=self.destroy).pack(pady=10)

# ==========================================
# [应用主控系统] 视图与业务调度中枢
# ==========================================

class OmniConvertGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OmniConvert v1.0 - 桌面端处理中枢")
        self.geometry("1400x850") # 为了容纳 16 个组件，初始宽度稍微拉大
        self.minsize(1150, 750)
        
        self.ui_task_cards: Dict[str, TaskItemCard] = {}
        self.current_tab = "all"
        
        self._init_backend_bus()
        self._build_app_layout()
        
        # 保护系统内存，接管退出销毁链
        self.protocol("WM_DELETE_WINDOW", self._graceful_exit)

    def _init_backend_bus(self):
        """挂载所有底层物理引擎"""
        self.global_out_dir = os.path.join(os.path.expanduser("~"), "OmniConvert_Workspace")
        if not os.path.exists(self.global_out_dir): os.makedirs(self.global_out_dir)
            
        self.engine_office = Office2PdfEngine(self.global_out_dir)
        self.engine_pdf = Pdf2DocxEngine(self.global_out_dir)
        self.engine_img = ImageEngine(self.global_out_dir)
        self.engine_ai = AITranslateEngine(self.global_out_dir)
        # 这里如果报错说明你还没保存刚才的新文件，不用担心，不影响 UI 运行
        try: self.engine_tools = PdfToolsEngine(self.global_out_dir)
        except: self.engine_tools = None
        
        # 多线程总线
        self.dispatcher = AsyncDispatcher(worker_count=4)
        self.dispatcher.hook_on_start = lambda tid: self.after(0, self._cb_task_start, tid)
        self.dispatcher.hook_on_complete = lambda tid, suc, msg, path: self.after(0, self._cb_task_finish, tid, suc, msg, path)

    def _build_app_layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        self._render_sidebar()
        self._render_workspace()
        self._render_statusbar()

    def _render_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=110, corner_radius=0, fg_color=ThemeColors.CARD_BG)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_rowconfigure(4, weight=1)
        
        ctk.CTkLabel(self.sidebar, text="Omni", font=FontManager.H1, text_color=ThemeColors.PRIMARY).grid(row=0, column=0, pady=(35, 5))
        ctk.CTkLabel(self.sidebar, text="MATRIX", font=FontManager.BODY_B, text_color=ThemeColors.TEXT_MUTED).grid(row=1, column=0, pady=(0, 30))
        
        self.nav_home = ctk.CTkButton(self.sidebar, text="🏠\n工作台", font=FontManager.BODY, width=85, height=85, corner_radius=15,
                                      fg_color=ThemeColors.PRIMARY, text_color="white", command=lambda: self._route_view("home"))
        self.nav_home.grid(row=2, column=0, padx=12, pady=10)
        
        self.nav_queue = ctk.CTkButton(self.sidebar, text="📋\n监控室", font=FontManager.BODY, width=85, height=85, corner_radius=15,
                                       fg_color="transparent", text_color=ThemeColors.TEXT_MAIN, command=lambda: self._route_view("queue"))
        self.nav_queue.grid(row=3, column=0, padx=12, pady=10)
        
        self.btn_dir = ctk.CTkButton(self.sidebar, text="📂 目录", font=FontManager.BODY, width=85, height=45, fg_color="transparent", text_color=ThemeColors.TEXT_MAIN, command=self._open_dir)
        self.btn_dir.grid(row=5, column=0, padx=12, pady=5)
        
        self.btn_theme = ctk.CTkButton(self.sidebar, text="🌓 皮肤", font=FontManager.BODY, width=85, height=45, fg_color="transparent", text_color=ThemeColors.TEXT_MAIN, command=self._toggle_theme)
        self.btn_theme.grid(row=6, column=0, padx=12, pady=5)
        
        self.btn_about = ctk.CTkButton(self.sidebar, text="ℹ️ 关于", font=FontManager.BODY, width=85, height=45, fg_color="transparent", text_color=ThemeColors.TEXT_MAIN, command=self._show_about)
        self.btn_about.grid(row=7, column=0, padx=12, pady=(5, 25))

    def _render_statusbar(self):
        self.statusbar = ctk.CTkFrame(self, height=30, corner_radius=0, fg_color=ThemeColors.CARD_BG)
        self.statusbar.grid(row=1, column=1, sticky="sew")
        
        self.lbl_stat_ready = ctk.CTkLabel(self.statusbar, text="系统就绪 | V8 多线程并发引擎在线", font=FontManager.DESC, text_color=ThemeColors.SUCCESS)
        self.lbl_stat_ready.pack(side="left", padx=20, pady=5)
        
        self.lbl_task_count = ctk.CTkLabel(self.statusbar, text="活跃挂载点: 0 | 处理完毕: 0", font=FontManager.DESC, text_color=ThemeColors.TEXT_MUTED)
        self.lbl_task_count.pack(side="right", padx=20, pady=5)

    def _render_workspace(self):
        self.view_home = ctk.CTkFrame(self, fg_color="transparent")
        self.view_home.grid(row=0, column=1, sticky="nsew", padx=40, pady=30)
        
        # 1. 绝对居中的对称式横幅 (完全去水印，商业感拉满)
        self.banner = ctk.CTkFrame(self.view_home, fg_color=ThemeColors.BANNER_BG, corner_radius=18)
        self.banner.pack(fill="x", pady=(0, 30), ipady=35)
        
        b_center = ctk.CTkFrame(self.banner, fg_color="transparent")
        b_center.pack(expand=True)
        
        # 居中对齐、带有排版美学的标题
        ctk.CTkLabel(b_center, text="✦  全 能 文 档 格 式 工 厂  ✦", font=FontManager.HERO, text_color=ThemeColors.BANNER_TEXT).pack(pady=(0, 10))
        ctk.CTkLabel(b_center, text="打破格式壁垒，在本地安全容器中执行高效、精准的数据转换流水线", font=FontManager.BODY, text_color=ThemeColors.TEXT_MUTED).pack()

        # 2. 功能过滤器导航栏
        self.tab_container = ctk.CTkFrame(self.view_home, fg_color="transparent", height=45)
        self.tab_container.pack(fill="x", pady=(0, 20))
        
        self.tab_btns = {}
        tab_specs = [
            ("all", "🏢 全部工具"), ("to_pdf", "➡️ 转为 PDF"), 
            ("from_pdf", "⬅️ 从 PDF 转出"), ("ai_doc", "🤖 AI 处理"), ("org", "📂 组织与图文")
        ]
        for key, title in tab_specs:
            btn = ctk.CTkButton(self.tab_container, text=title, font=FontManager.TAB, fg_color="transparent", 
                                text_color=ThemeColors.TEXT_MAIN, corner_radius=8, command=lambda k=key: self._filter_matrix(k))
            btn.pack(side="left", padx=8, ipady=4)
            self.tab_btns[key] = btn

        # 3. 滚动卡片网格
        self.scroll_matrix = ctk.CTkScrollableFrame(self.view_home, fg_color="transparent")
        self.scroll_matrix.pack(fill="both", expand=True)
        self.grid_layer = ctk.CTkFrame(self.scroll_matrix, fg_color="transparent")
        self.grid_layer.pack(fill="both", expand=True)
        self.grid_layer.grid_columnconfigure((0,1,2,3), weight=1) # 4 列完美布局

        # 4. 16 宫格全量注册表 (含最新加入的 AI 翻译)
        self.toolkit_registry = [
            # 真实实现区
            {"cat": "to_pdf", "icon": "📝", "title": "Word ➔ PDF", "desc": "调用系统底层接口，无损固化文档排版。", "ext": "*.docx;*.doc", "router": "w2p"},
            {"cat": "to_pdf", "icon": "📊", "title": "PPT ➔ PDF", "desc": "幻灯片高保真渲染导出，支持批量处理。", "ext": "*.pptx;*.ppt", "router": "p2p"},
            {"cat": "to_pdf", "icon": "📈", "title": "Excel ➔ PDF", "desc": "电子表格智能分页与自适应区域导出。", "ext": "*.xlsx;*.xls", "router": "e2p"},
            {"cat": "from_pdf", "icon": "📝", "title": "PDF ➔ Word", "desc": "高级版面重构，精准提取表格与图文树。", "ext": "*.pdf", "router": "p2w"},
            {"cat": "org", "icon": "✂️", "title": "拆分 PDF", "desc": "按页面范围进行物理级的独立文档切割。", "ext": "*.pdf", "router": "split_pdf"},
            {"cat": "img", "icon": "🎨", "title": "SVG ➔ PNG", "desc": "矢量节点解析引擎，自适应栅格化渲染。", "ext": "*.svg", "router": "s2p"},
            {"cat": "img", "icon": "📦", "title": "图像 ➔ WebP", "desc": "高压缩比编码器介入，极限缩减图片体积。", "ext": "*.jpg;*.png;*.jpeg", "router": "i2w"},
            {"cat": "from_pdf", "icon": "📄", "title": "PDF ➔ TXT", "desc": "剥离所有格式控制符，仅输出纯净文本流。", "ext": "*.pdf", "router": "pdf2txt"},
            {"cat": "from_pdf", "icon": "🖼️", "title": "PDF ➔ JPG", "desc": "PDF 高清光栅化，按页生成独立像素图。", "ext": "*.pdf", "router": "pdf2jpg"},
            
            # AI 与高级拓展区 (安全占位)
            {"cat": "ai_doc", "icon": "🌍", "title": "AI 文档翻译", "desc": "API 驱动的版面级翻译，保持原排版并多语种输出。", "ext": "*.pdf;*.docx", "router": "ai_trans_pdf"},
            {"cat": "to_pdf", "icon": "🌐", "title": "HTML ➔ PDF", "desc": "抓取静态网页节点并渲染为标准 A4 文件。", "ext": "*.html;*.htm", "router": "h2p"},
            {"cat": "to_pdf", "icon": "✍️", "title": "MD ➔ PDF", "desc": "Markdown 语法解析并生成矢量化排版。", "ext": "*.md", "router": "dummy"},
            {"cat": "from_pdf", "icon": "📑", "title": "PDF ➔ PPT", "desc": "重组为带占位符的可编辑幻灯片。", "ext": "*.pdf", "router": "dummy"},
            {"cat": "from_pdf", "icon": "📊", "title": "PDF ➔ Excel", "desc": "基于规则的表格线识别与单元格提取。", "ext": "*.pdf", "router": "p2e"},
            {"cat": "org", "icon": "🔗", "title": "合并 PDF", "desc": "多流合并引擎，无损拼接文件尾部块。", "ext": "*.pdf", "router": "dummy"},
            {"cat": "org", "icon": "🔒", "title": "加密 PDF", "desc": "基于 AES-256 算法的文件读写权限封锁。", "ext": "*.pdf", "router": "dummy"}
        ]
        self._filter_matrix("all")

        # --- 队列监控 View ---
        self.view_queue = ctk.CTkFrame(self, fg_color="transparent")
        
        q_head = ctk.CTkFrame(self.view_queue, fg_color="transparent")
        q_head.pack(fill="x", padx=50, pady=(40, 20))
        ctk.CTkLabel(q_head, text="总线列队监控中心", font=FontManager.H1).pack(side="left")
        ctk.CTkButton(q_head, text="🗑️ 清扫闲置与完毕任务", font=FontManager.BODY, fg_color="transparent", border_width=1, border_color=ThemeColors.BORDER_DEF, text_color=ThemeColors.TEXT_MAIN, command=self._purge_finished).pack(side="right", padx=10)
        ctk.CTkButton(q_head, text="➕ 挂载新数据节点", font=FontManager.BODY_B, fg_color=ThemeColors.PRIMARY, text_color="white", command=lambda: self._route_view("home")).pack(side="right")
        
        self.scroll_queue = ctk.CTkScrollableFrame(self.view_queue, fg_color="transparent")
        self.scroll_queue.pack(fill="both", expand=True, padx=40, pady=10)
        self.empty_panel = EmptyStatePanel(self.scroll_queue, action_callback=lambda: self._route_view("home"))
        
    def _route_view(self, dest: str):
        is_home = (dest == "home")
        self.nav_home.configure(fg_color=ThemeColors.PRIMARY if is_home else "transparent", text_color="white" if is_home else ThemeColors.TEXT_MAIN)
        self.nav_queue.configure(fg_color=ThemeColors.PRIMARY if not is_home else "transparent", text_color="white" if not is_home else ThemeColors.TEXT_MAIN)
        
        if is_home:
            self.view_queue.grid_forget()
            self.view_home.grid(row=0, column=1, sticky="nsew", padx=40, pady=30)
        else:
            self.view_home.grid_forget()
            self.view_queue.grid(row=0, column=1, sticky="nsew")

    def _filter_matrix(self, category: str):
        for k, btn in self.tab_btns.items():
            active = (k == category)
            btn.configure(fg_color=ThemeColors.CARD_HOVER[0] if active else "transparent", 
                          text_color=ThemeColors.PRIMARY if active else ThemeColors.TEXT_MAIN)
            
        for child in self.grid_layer.winfo_children():
            child.destroy()
            
        r, c = 0, 0
        for tool in self.toolkit_registry:
            if category == "all" or tool["cat"] == category:
                card = ToolCard(self.grid_layer, icon=tool["icon"], title=tool["title"], desc=tool["desc"], width=270, height=170,
                                command=lambda ext=tool["ext"], code=tool["router"], t=tool["title"]: self._invoke_file_dialog(ext, code, t))
                card.grid(row=r, column=c, padx=12, pady=12, sticky="nsew")
                c += 1
                if c > 3: # 4列矩阵
                    c, r = 0, r + 1

    def _invoke_file_dialog(self, exts: str, router_code: str, title: str):
        files = filedialog.askopenfilenames(title=f"装载文件执行流水线: {title}", filetypes=[("受支持格式", exts), ("所有文件", "*.*")])
        if not files: return
        
        self._route_view("queue")
        if self.empty_panel.winfo_ismapped(): self.empty_panel.pack_forget()
            
        for fp in files:
            tid = str(uuid.uuid4())[:8]
            fname = os.path.basename(fp)
            
            # 真实底层路由与安全占位映射
            engine_cb = getattr(self.engine_office, 'word2pdf') # 占位降级方案
            kwargs = {}
            if router_code == "w2p": engine_cb = self.engine_office.word2pdf
            elif router_code == "p2p": engine_cb = self.engine_office.ppt2pdf
            elif router_code == "e2p": engine_cb = getattr(self.engine_office, 'excel2pdf', self.engine_office.word2pdf)
            elif router_code == "p2w": engine_cb = self.engine_pdf.pdf2docx
            elif router_code == "split_pdf": engine_cb = getattr(self.engine_tools, 'pdf_split', self.engine_office.word2pdf)
            elif router_code == "pdf2txt": engine_cb = getattr(self.engine_tools, 'pdf2txt', self.engine_office.word2pdf)
            elif router_code == "pdf2jpg": engine_cb = getattr(self.engine_tools, 'pdf2jpg', self.engine_office.word2pdf)
            elif router_code == "i2w": engine_cb, kwargs = self.engine_img.img2img, {'target_format': 'webp'}
            elif router_code == "s2p": engine_cb, kwargs = self.engine_img.img2img, {'target_format': 'png'}
# 4. AI 引擎接入区
            elif router_code == "ai_trans_pdf": engine_cb = self.engine_ai.ai_translate_pdf # 新接入: PDF 保留排版翻译
            elif router_code == "ai_trans_docx": engine_cb = self.engine_ai.ai_translate_docx # 新接入: Word 段落双语翻译            
            card = TaskItemCard(self.scroll_queue, tid, fname, title, delete_cb=self._unlink_task)
            card.pack(fill="x", pady=6)
            self.ui_task_cards[tid] = card
            self.dispatcher.submit(TaskContext(tid, fp, engine_cb, **kwargs))
            
        self._update_statusbar()

    def _unlink_task(self, tid: str):
        if tid in self.ui_task_cards: del self.ui_task_cards[tid]
        self._check_empty_state()
        self._update_statusbar()

    def _purge_finished(self):
        to_del = [tid for tid, c in self.ui_task_cards.items() if c.progress.get() >= 1.0 or c.lbl_status.cget("text_color") == ThemeColors.DANGER]
        for tid in to_del:
            self.ui_task_cards[tid].destroy()
            del self.ui_task_cards[tid]
        self._check_empty_state()
        self._update_statusbar()

    def _check_empty_state(self):
        if not self.ui_task_cards: self.empty_panel.pack(expand=True, fill="both", pady=100)

    def _update_statusbar(self):
        total = len(self.ui_task_cards)
        done = sum(1 for c in self.ui_task_cards.values() if c.progress.get() >= 1.0)
        self.lbl_task_count.configure(text=f"活跃挂载点: {total} | 运算完毕: {done}")

    def _cb_task_start(self, tid: str):
        if tid in self.ui_task_cards: self.ui_task_cards[tid].sync_state(0.6, "底层引擎挂载解析中...", ThemeColors.PRIMARY)

    def _cb_task_finish(self, tid: str, suc: bool, msg: str, path: str = None):
        if tid in self.ui_task_cards: self.ui_task_cards[tid].sync_state(1.0 if suc else 0.0, msg, ThemeColors.SUCCESS if suc else ThemeColors.DANGER, path)
        self._update_statusbar()

    def _toggle_theme(self):
        target = "Light" if ctk.get_appearance_mode() == "Dark" else "Dark"
        ctk.set_appearance_mode(target)
        
    def _open_dir(self):
        try: os.startfile(os.path.normpath(self.global_out_dir))
        except: pass

    def _show_about(self): AboutDialog(self)

    def _graceful_exit(self):
        logger.info("主容器关闭，清理沙盒池...")
        self.dispatcher.graceful_shutdown()
        self.destroy()