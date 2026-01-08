#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - Windows文件绿色清理工具
面向Windows用户的绿色免安装文件清理工具
"""

import sys
import os
import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import logging

from config import (
    APP_NAME, VERSION, WINDOW_WIDTH, WINDOW_HEIGHT,
    WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT, CLEAN_CATEGORIES
)

# Lazy import for faster startup - these modules are loaded on demand
_disk_manager = None
_cleaner_logic = None
_log_manager_instance = None
_duplicate_finder = None
_advanced_cleaner = None

def _get_log_manager():
    """Lazy load LogManager"""
    global _log_manager_instance
    if _log_manager_instance is None:
        from log_manager import LogManager
        _log_manager_instance = LogManager()
    return _log_manager_instance

def _get_disk_manager_class():
    """Lazy load DiskManager class"""
    from disk_manager import DiskManager
    return DiskManager

def _get_cleaner_logic_class():
    """Lazy load CleanerLogic class"""
    from cleaner_logic import CleanerLogic
    return CleanerLogic

def _get_duplicate_finder_class():
    """Lazy load DuplicateFinder class"""
    from duplicate_finder import DuplicateFinder
    return DuplicateFinder

def _get_advanced_cleaner_class():
    """Lazy load AdvancedCleaner class"""
    from advanced_cleaner import AdvancedCleaner
    return AdvancedCleaner

def _get_backup_manager_window():
    """Lazy load BackupManagerWindow class"""
    from backup_manager import BackupManagerWindow
    return BackupManagerWindow

# Configure logging
logger = logging.getLogger('LightSpeedCleaner')


class LightSpeedCleanerApp(tk.Tk):
    """轻速清理主应用程序"""
    
    # Mapping from scan_results keys to UI category/item keys
    SCAN_TO_UI_MAPPING = {
        'temp': ('system_junk', 'temp'),
        'recycle': ('system_junk', 'recycle'),
        'cache': ('system_junk', 'browser_cache'),
        'logs': ('system_junk', 'logs'),
        'updates': ('system_junk', 'updates'),
        'thumbnails': ('system_junk', 'thumbnails'),
        'prefetch': ('system_junk', 'prefetch'),
        'error_reports': ('system_junk', 'error_reports'),
        'memory_dumps': ('system_junk', 'memory_dumps'),
        'old_windows': ('redundant_files', 'old_windows'),
        'empty_folders': ('redundant_files', 'empty_folders'),
        'large_files': ('redundant_files', 'large_files'),
        'installer_cache': ('redundant_files', 'installer_cache'),
        'junk_tmp': ('full_disk_scan', 'junk_tmp'),
        'junk_cache': ('full_disk_scan', 'junk_cache'),
        'junk_msp': ('full_disk_scan', 'junk_msp'),
        'junk_bak': ('full_disk_scan', 'junk_bak'),
        'junk_log': ('full_disk_scan', 'junk_log'),
    }
    
    def __init__(self):
        super().__init__()
        
        # Lazy initialized components (loaded on first access for faster startup)
        self._disk_manager = None
        self._cleaner = None
        self._duplicate_finder = None
        self._advanced_cleaner = None
        self._log_manager = None
        
        # 状态变量
        self.scan_results = {}
        self.selected_drives = {}  # {letter: BooleanVar}
        self.selected_categories = {}  # {category_key: {item_key: BooleanVar}}
        self.category_stats_labels = {}  # {(cat_key, item_key): Label} - for showing scan stats
        self.is_scanning = False
        self.is_cleaning = False
        
        # Animation state
        self.animation_running = False
        self.animation_frame = 0
        self.animation_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        
        # 线程通信队列
        self.scan_queue = queue.Queue()
        self.clean_queue = queue.Queue()
        
        # 配置窗口
        self._setup_window()
        
        # 创建界面
        self._create_widgets()
        
        # 初始化数据
        self._init_data()
    
    # ==================== Lazy loading properties ====================
    
    @property
    def disk_manager(self):
        """Lazy load DiskManager"""
        if self._disk_manager is None:
            self._disk_manager = _get_disk_manager_class()()
        return self._disk_manager
    
    @property
    def cleaner(self):
        """Lazy load CleanerLogic"""
        if self._cleaner is None:
            self._cleaner = _get_cleaner_logic_class()()
        return self._cleaner
    
    @property
    def duplicate_finder(self):
        """Lazy load DuplicateFinder"""
        if self._duplicate_finder is None:
            self._duplicate_finder = _get_duplicate_finder_class()()
        return self._duplicate_finder
    
    @property
    def advanced_cleaner(self):
        """Lazy load AdvancedCleaner"""
        if self._advanced_cleaner is None:
            self._advanced_cleaner = _get_advanced_cleaner_class()()
        return self._advanced_cleaner
    
    @property
    def log_manager(self):
        """Lazy load LogManager"""
        if self._log_manager is None:
            self._log_manager = _get_log_manager()
        return self._log_manager
    
    def _setup_window(self):
        """配置窗口"""
        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.resizable(True, True)  # Allow window resizing and maximizing
        
        # 设置窗口图标（如果存在）
        icon_path = os.path.join(os.path.dirname(__file__), 'icons', 'cleaner.ico')
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
        
        # 配置样式
        self._setup_styles()
    
    def _setup_styles(self):
        """配置样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 自定义按钮样式
        style.configure('Action.TButton', font=('Microsoft YaHei UI', 10), padding=5)
        style.configure('Primary.TButton', font=('Microsoft YaHei UI', 10, 'bold'), padding=8)
        
        # 自定义标签样式
        style.configure('Header.TLabel', font=('Microsoft YaHei UI', 11, 'bold'))
        style.configure('Status.TLabel', font=('Microsoft YaHei UI', 9))
        style.configure('Warning.TLabel', font=('Microsoft YaHei UI', 9), foreground='#d32f2f')
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部区域 - 标题和系统信息
        self._create_header(main_frame)
        
        # 中间区域 - 三列布局
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 左侧 - 盘符选择
        self._create_drive_panel(content_frame)
        
        # 中间 - 清理项列表
        self._create_category_panel(content_frame)
        
        # 右侧 - 操作和进度
        self._create_action_panel(content_frame)
        
        # 底部区域 - 状态和安全提示
        self._create_footer(main_frame)
    
    def _create_header(self, parent):
        """创建顶部区域"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 标题
        title_label = ttk.Label(header_frame, text=f"{APP_NAME} v{VERSION}", 
                                font=('Microsoft YaHei UI', 14, 'bold'))
        title_label.pack(side=tk.LEFT)
        
        # 系统信息
        self.disk_info_label = ttk.Label(header_frame, text="磁盘信息加载中...", 
                                         style='Status.TLabel')
        self.disk_info_label.pack(side=tk.RIGHT)
    
    def _create_drive_panel(self, parent):
        """创建盘符选择面板"""
        drive_frame = ttk.LabelFrame(parent, text="盘符选择", padding="5")
        drive_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        drive_frame.configure(width=180)
        drive_frame.pack_propagate(False)  # Prevent frame from shrinking
        
        # 盘符列表容器
        self.drive_list_frame = ttk.Frame(drive_frame)
        self.drive_list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 刷新按钮
        refresh_btn = ttk.Button(drive_frame, text="刷新盘符", command=self._refresh_drives)
        refresh_btn.pack(fill=tk.X, pady=(5, 0))
    
    def _create_category_panel(self, parent):
        """创建清理项分类面板"""
        # Main container frame for categories and log
        main_container = ttk.Frame(parent)
        main_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # Category frame (upper part)
        category_frame = ttk.LabelFrame(main_container, text="清理项分类", padding="5")
        category_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # 创建滚动区域
        canvas = tk.Canvas(category_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(category_frame, orient="vertical", command=canvas.yview)
        self.category_content = ttk.Frame(canvas)
        
        self.category_content.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.category_content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 鼠标滚轮绑定
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # 全选/取消全选按钮
        btn_frame = ttk.Frame(category_frame)
        btn_frame.pack(fill=tk.X, pady=(5, 0))
        
        select_all_btn = ttk.Button(btn_frame, text="全选", command=self._select_all_categories)
        select_all_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        deselect_all_btn = ttk.Button(btn_frame, text="取消全选", command=self._deselect_all_categories)
        deselect_all_btn.pack(side=tk.LEFT)
        
        # Real-time log frame (lower part)
        log_frame = ttk.LabelFrame(main_container, text="实时日志", padding="5")
        log_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))
        log_frame.configure(height=120)
        log_frame.pack_propagate(False)
        
        # Log text area with scrollbar
        self.log_text = tk.Text(log_frame, height=5, wrap=tk.WORD, 
                                font=('Consolas', 9), bg='#1e1e1e', fg='#d4d4d4',
                                insertbackground='#d4d4d4')
        log_scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Configure log text tags for colored output
        self.log_text.tag_configure('info', foreground='#4fc3f7')
        self.log_text.tag_configure('success', foreground='#81c784')
        self.log_text.tag_configure('warning', foreground='#ffb74d')
        self.log_text.tag_configure('error', foreground='#e57373')
        self.log_text.tag_configure('category', foreground='#ce93d8')
        
        self.log_text.config(state=tk.DISABLED)
    
    def _create_action_panel(self, parent):
        """创建操作面板"""
        action_frame = ttk.LabelFrame(parent, text="操作", padding="10")
        action_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        action_frame.configure(width=200)
        action_frame.pack_propagate(False)  # Prevent frame from shrinking
        
        # 扫描按钮
        self.scan_btn = ttk.Button(action_frame, text="扫描系统", 
                                   command=self._start_scan, style='Primary.TButton')
        self.scan_btn.pack(fill=tk.X, pady=2)
        
        # 暂停/继续按钮
        self.pause_btn = ttk.Button(action_frame, text="暂停", 
                                    command=self._toggle_pause, state=tk.DISABLED)
        self.pause_btn.pack(fill=tk.X, pady=2)
        
        # 取消按钮
        self.cancel_btn = ttk.Button(action_frame, text="取消", 
                                     command=self._cancel_operation, state=tk.DISABLED)
        self.cancel_btn.pack(fill=tk.X, pady=2)
        
        # 分隔线
        ttk.Separator(action_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # 清理按钮
        self.clean_btn = ttk.Button(action_frame, text="一键清理", 
                                    command=self._start_clean, state=tk.DISABLED,
                                    style='Primary.TButton')
        self.clean_btn.pack(fill=tk.X, pady=2)
        
        # 预览按钮
        self.preview_btn = ttk.Button(action_frame, text="预览详情", 
                                      command=self._show_preview, state=tk.DISABLED)
        self.preview_btn.pack(fill=tk.X, pady=2)
        
        # 导出日志按钮
        self.export_btn = ttk.Button(action_frame, text="导出日志", 
                                     command=self._export_log)
        self.export_btn.pack(fill=tk.X, pady=2)
        
        # 备份管理按钮
        self.backup_btn = ttk.Button(action_frame, text="备份管理", 
                                     command=self._open_backup_manager)
        self.backup_btn.pack(fill=tk.X, pady=2)
        
        # 分隔线
        ttk.Separator(action_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # 系统工具按钮
        tools_frame = ttk.LabelFrame(action_frame, text="系统工具", padding="5")
        tools_frame.pack(fill=tk.X)
        
        self.disk_cleanup_btn = ttk.Button(tools_frame, text="磁盘清理", 
                                           command=self._open_disk_cleanup)
        self.disk_cleanup_btn.pack(fill=tk.X, pady=1)
        
        self.storage_btn = ttk.Button(tools_frame, text="存储设置", 
                                      command=self._open_storage_settings)
        self.storage_btn.pack(fill=tk.X, pady=1)
        
        self.analyzer_btn = ttk.Button(tools_frame, text="磁盘分析", 
                                       command=self._open_disk_analyzer)
        self.analyzer_btn.pack(fill=tk.X, pady=1)
        
        self.memory_btn = ttk.Button(tools_frame, text="内存优化", 
                                     command=self._optimize_memory)
        self.memory_btn.pack(fill=tk.X, pady=1)
        
        self.restore_btn = ttk.Button(tools_frame, text="清理还原点", 
                                      command=self._delete_restore_points)
        self.restore_btn.pack(fill=tk.X, pady=1)
        
        self.custom_path_btn = ttk.Button(tools_frame, text="自定义路径", 
                                          command=self._manage_custom_paths)
        self.custom_path_btn.pack(fill=tk.X, pady=1)
        
        # 分隔线
        ttk.Separator(action_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # 进度显示
        progress_frame = ttk.Frame(action_frame)
        progress_frame.pack(fill=tk.X, pady=5)
        
        # Animation and status row
        status_row = ttk.Frame(progress_frame)
        status_row.pack(fill=tk.X)
        
        self.animation_label = ttk.Label(status_row, text="", font=('Consolas', 12), foreground='#1976D2')
        self.animation_label.pack(side=tk.LEFT)
        
        self.progress_label = ttk.Label(status_row, text="就绪", style='Status.TLabel')
        self.progress_label.pack(side=tk.LEFT, padx=(5, 0))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 统计信息
        self.stats_label = ttk.Label(progress_frame, text="", style='Status.TLabel')
        self.stats_label.pack(fill=tk.X)
        
        # 安全选项
        ttk.Separator(action_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        options_frame = ttk.LabelFrame(action_frame, text="安全选项", padding="5")
        options_frame.pack(fill=tk.X)
        
        self.simulate_var = tk.BooleanVar(value=False)
        simulate_check = ttk.Checkbutton(options_frame, text="模拟模式", 
                                         variable=self.simulate_var)
        simulate_check.pack(anchor=tk.W)
        
        self.backup_var = tk.BooleanVar(value=True)
        backup_check = ttk.Checkbutton(options_frame, text="删除前备份", 
                                       variable=self.backup_var)
        backup_check.pack(anchor=tk.W)
    
    def _create_footer(self, parent):
        """创建底部区域"""
        footer_frame = ttk.Frame(parent)
        footer_frame.pack(fill=tk.X, pady=(5, 0))
        
        # 状态标签
        self.status_label = ttk.Label(footer_frame, text="就绪", style='Status.TLabel')
        self.status_label.pack(side=tk.LEFT)
        
        # 安全提示
        warning_label = ttk.Label(footer_frame, 
                                  text="⚠ 安全提示：请勿清理系统关键目录，风险自负", 
                                  style='Warning.TLabel')
        warning_label.pack(side=tk.RIGHT)
    
    def _init_data(self):
        """初始化数据"""
        # 加载盘符
        self._refresh_drives()
        
        # 创建清理项分类
        self._create_categories()
        
        # 更新磁盘信息
        self._update_disk_info()
    
    def _append_log(self, message, tag='info'):
        """Append message to real-time log display"""
        self.log_text.config(state=tk.NORMAL)
        timestamp = datetime.datetime.now().strftime('%H:%M:%S')
        self.log_text.insert(tk.END, f"[{timestamp}] ", 'info')
        self.log_text.insert(tk.END, f"{message}\n", tag)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _clear_log(self):
        """Clear the log display"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete('1.0', tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _start_animation(self):
        """Start the working animation"""
        self.animation_running = True
        self.animation_frame = 0
        self._update_animation()
    
    def _stop_animation(self):
        """Stop the working animation"""
        self.animation_running = False
        self.animation_label.config(text="")
    
    def _update_animation(self):
        """Update the animation frame"""
        if self.animation_running:
            self.animation_label.config(text=self.animation_chars[self.animation_frame])
            self.animation_frame = (self.animation_frame + 1) % len(self.animation_chars)
            self.after(80, self._update_animation)
    
    def _refresh_drives(self):
        """刷新盘符列表"""
        # 清空现有列表
        for widget in self.drive_list_frame.winfo_children():
            widget.destroy()
        
        self.selected_drives.clear()
        
        # 获取所有盘符
        drives = self.disk_manager.get_all_drives(refresh=True)
        default_drives = self.disk_manager.get_default_selected_drives()
        
        for drive in drives:
            letter = drive['letter']
            
            # 创建复选框
            var = tk.BooleanVar(value=letter in default_drives)
            self.selected_drives[letter] = var
            
            frame = ttk.Frame(self.drive_list_frame)
            frame.pack(fill=tk.X, pady=2)
            
            check = ttk.Checkbutton(frame, text=f"{letter}:", variable=var)
            check.pack(side=tk.LEFT)
            
            # 显示盘符信息
            info_text = f"{drive['free_gb']:.1f}GB 可用"
            if drive.get('volume_name'):
                info_text = f"({drive['volume_name']}) {info_text}"
            
            info_label = ttk.Label(frame, text=info_text, 
                                   font=('Microsoft YaHei UI', 8))
            info_label.pack(side=tk.LEFT, padx=(5, 0))
    
    def _create_categories(self):
        """创建清理项分类"""
        # 清空现有内容
        for widget in self.category_content.winfo_children():
            widget.destroy()
        
        self.selected_categories.clear()
        self.category_stats_labels.clear()
        self.category_select_all_vars = {}  # Store select-all checkbox variables
        
        # 遍历分类
        for cat_key, cat_info in CLEAN_CATEGORIES.items():
            cat_name = cat_info['name']
            items = cat_info['items']
            
            self.selected_categories[cat_key] = {}
            
            # 创建分类框架
            cat_frame = ttk.LabelFrame(self.category_content, text=cat_name, padding="5")
            cat_frame.pack(fill=tk.X, pady=5, padx=5)
            
            # 创建分类全选复选框和统计标签
            cat_header_frame = ttk.Frame(cat_frame)
            cat_header_frame.pack(fill=tk.X, pady=(0, 5))
            
            select_all_var = tk.BooleanVar(value=False)
            self.category_select_all_vars[cat_key] = select_all_var
            
            select_all_check = ttk.Checkbutton(
                cat_header_frame, 
                text="全选本类", 
                variable=select_all_var,
                command=lambda ck=cat_key: self._toggle_category_select_all(ck)
            )
            select_all_check.pack(side=tk.LEFT)
            
            # 分类统计标签
            cat_stats_label = ttk.Label(cat_header_frame, text="", 
                                        font=('Microsoft YaHei UI', 9, 'bold'),
                                        foreground='#388E3C')
            cat_stats_label.pack(side=tk.RIGHT)
            self.category_stats_labels[(cat_key, '_total')] = cat_stats_label
            
            ttk.Separator(cat_frame, orient='horizontal').pack(fill=tk.X, pady=2)
            
            # 创建清理项
            for item_key, item_info in items.items():
                item_name = item_info['name']
                item_desc = item_info.get('description', '')
                
                # 默认未勾选（符合PRD要求）
                var = tk.BooleanVar(value=False)
                self.selected_categories[cat_key][item_key] = var
                
                item_frame = ttk.Frame(cat_frame)
                item_frame.pack(fill=tk.X, pady=1)
                
                check = ttk.Checkbutton(item_frame, text=item_name, variable=var)
                check.pack(side=tk.LEFT)
                
                if item_desc:
                    # 创建提示
                    tip_label = ttk.Label(item_frame, text=f"({item_desc})", 
                                          font=('Microsoft YaHei UI', 8),
                                          foreground='gray')
                    tip_label.pack(side=tk.LEFT, padx=(5, 0))
                
                # 创建统计标签（用于显示扫描结果）
                stats_label = ttk.Label(item_frame, text="", 
                                        font=('Microsoft YaHei UI', 8, 'bold'),
                                        foreground='#1976D2')
                stats_label.pack(side=tk.RIGHT, padx=(10, 0))
                self.category_stats_labels[(cat_key, item_key)] = stats_label
    
    def _toggle_category_select_all(self, cat_key):
        """切换分类全选状态"""
        select_all = self.category_select_all_vars[cat_key].get()
        for var in self.selected_categories[cat_key].values():
            var.set(select_all)
    
    def _update_disk_info(self):
        """更新磁盘信息显示"""
        try:
            info_parts = []
            for letter, var in self.selected_drives.items():
                if var.get():
                    disk_info = self.cleaner.get_disk_info(letter)
                    info_parts.append(
                        f"{letter}: {disk_info['free']:.1f}GB可用 ({disk_info['percent']}%已用)"
                    )
            
            if info_parts:
                self.disk_info_label.config(text=" | ".join(info_parts))
            else:
                self.disk_info_label.config(text="请选择盘符")
        except Exception as e:
            logger.error(f"更新磁盘信息失败: {e}")
    
    def _select_all_categories(self):
        """全选所有清理项"""
        for cat_items in self.selected_categories.values():
            for var in cat_items.values():
                var.set(True)
    
    def _deselect_all_categories(self):
        """取消全选所有清理项"""
        for cat_items in self.selected_categories.values():
            for var in cat_items.values():
                var.set(False)
    
    def _get_selected_drives(self):
        """获取选中的盘符"""
        return [letter for letter, var in self.selected_drives.items() if var.get()]
    
    def _get_selected_categories(self):
        """获取选中的清理项"""
        selected = []
        for cat_key, cat_items in self.selected_categories.items():
            for item_key, var in cat_items.items():
                if var.get():
                    selected.append((cat_key, item_key))
        return selected
    
    # ==================== 扫描相关 ====================
    
    def _start_scan(self):
        """开始扫描"""
        drives = self._get_selected_drives()
        categories = self._get_selected_categories()
        
        if not drives:
            messagebox.showwarning("提示", "请至少选择一个盘符")
            return
        
        if not categories:
            messagebox.showwarning("提示", "请至少选择一个清理项")
            return
        
        # 更新UI状态
        self.is_scanning = True
        self._update_ui_state()
        
        # Clear previous stats
        for label in self.category_stats_labels.values():
            label.config(text="")
        
        self.progress_bar['value'] = 0
        self.progress_label.config(text="正在扫描...")
        self.status_label.config(text="扫描中...")
        
        # Start animation and clear log
        self._start_animation()
        self._clear_log()
        self._append_log(f"开始扫描盘符: {', '.join(drives)}", 'info')
        
        # 记录日志
        self.log_manager.log_scan_start(drives, [c[1] for c in categories])
        
        # 启动扫描线程
        scan_thread = threading.Thread(target=self._scan_thread, args=(drives,))
        scan_thread.daemon = True
        scan_thread.start()
        
        # 检查队列
        self.after(100, self._check_scan_queue)
    
    def _scan_thread(self, drives):
        """扫描线程"""
        try:
            def progress_callback(current, total, message):
                self.scan_queue.put(('progress', (current, total, message)))
            
            def category_callback(category_key, items):
                # Send category update for real-time UI update
                self.scan_queue.put(('category_update', (category_key, items)))
            
            results = self.cleaner.scan_system(drives, progress_callback=progress_callback,
                                               category_callback=category_callback)
            self.scan_queue.put(('success', results))
        except Exception as e:
            logger.error(f"扫描出错: {e}")
            self.scan_queue.put(('error', str(e)))
    
    def _check_scan_queue(self):
        """检查扫描队列"""
        try:
            status, data = self.scan_queue.get_nowait()
            
            if status == 'progress':
                current, total, message = data
                progress = int((current / total) * 100) if total > 0 else 0
                self.progress_bar['value'] = progress
                self.progress_label.config(text=message)
                self.after(100, self._check_scan_queue)
            
            elif status == 'category_update':
                # Real-time update for a single category
                category_key, items = data
                self._update_single_category_stats(category_key, items)
                self.after(100, self._check_scan_queue)
            
            elif status == 'success':
                self.scan_results = data
                self._on_scan_finished()
            
            elif status == 'error':
                self._stop_animation()
                messagebox.showerror("扫描错误", f"扫描过程中出错: {data}")
                self._reset_ui_state()
        
        except queue.Empty:
            if self.is_scanning:
                self.after(100, self._check_scan_queue)
    
    # Category display names for logging
    CATEGORY_NAMES = {
        'temp': "临时文件",
        'recycle': "回收站",
        'cache': "浏览器缓存",
        'logs': "日志文件",
        'updates': "Windows更新缓存",
        'thumbnails': "缩略图缓存",
        'prefetch': "预读取文件",
        'old_windows': "旧Windows文件",
        'error_reports': "错误报告",
        'memory_dumps': "内存转储文件",
        'empty_folders': "空文件夹",
        'large_files': "大文件",
        'installer_cache': "安装程序缓存",
        'delivery_opt': "传递优化缓存",
        'app_cache': "应用程序缓存",
        'junk_tmp': ".tmp临时文件",
        'junk_cache': ".cache缓存文件",
        'junk_msp': ".msp补丁文件",
        'junk_bak': "备份文件",
        'junk_log': "日志文件"
    }
    
    def _update_single_category_stats(self, scan_key, items):
        """Real-time update for a single category's stats"""
        if scan_key not in self.SCAN_TO_UI_MAPPING:
            return
        
        cat_key, item_key = self.SCAN_TO_UI_MAPPING[scan_key]
        label_key = (cat_key, item_key)
        
        if label_key not in self.category_stats_labels:
            return
        
        item_count = len(items)
        item_size = sum(item['size'] for item in items)
        
        if item_count > 0:
            stats_text = f"[{item_count}个文件, {self.cleaner.format_size(item_size)}]"
            self.category_stats_labels[label_key].config(text=stats_text)
            
            # Auto-check items with results
            if cat_key in self.selected_categories and item_key in self.selected_categories[cat_key]:
                self.selected_categories[cat_key][item_key].set(True)
            
            # Log to real-time display
            category_name = self.CATEGORY_NAMES.get(scan_key, scan_key)
            self._append_log(f"✓ {category_name}: {item_count}个文件, {self.cleaner.format_size(item_size)}", 'category')
            
            # Update category total
            self._update_category_total(cat_key)
    
    def _update_category_total(self, cat_key):
        """Update the total stats for a category"""
        total_count = 0
        total_size = 0
        
        # Calculate total from all items in this category
        for scan_key, (c_key, item_key) in self.SCAN_TO_UI_MAPPING.items():
            if c_key != cat_key:
                continue
            label_key = (c_key, item_key)
            if label_key in self.category_stats_labels:
                label_text = self.category_stats_labels[label_key].cget('text')
                if label_text:
                    # Parse the stats text [N个文件, SIZE]
                    import re
                    match = re.search(r'\[(\d+)个文件', label_text)
                    if match:
                        total_count += int(match.group(1))
                    # Extract size - this is approximate
                    size_match = re.search(r',\s*([\d.]+)\s*(B|KB|MB|GB)', label_text)
                    if size_match:
                        size_val = float(size_match.group(1))
                        unit = size_match.group(2)
                        if unit == 'KB':
                            size_val *= 1024
                        elif unit == 'MB':
                            size_val *= 1024 ** 2
                        elif unit == 'GB':
                            size_val *= 1024 ** 3
                        total_size += size_val
        
        # Update total label
        total_label_key = (cat_key, '_total')
        if total_label_key in self.category_stats_labels and total_count > 0:
            total_text = f"小计: {total_count}个文件, {self.cleaner.format_size(int(total_size))}"
            self.category_stats_labels[total_label_key].config(text=total_text)
    
    def _on_scan_finished(self):
        """扫描完成处理"""
        self.is_scanning = False
        self._stop_animation()
        self._reset_ui_state()
        
        # 计算统计信息
        total_items = sum(len(items) for items in self.scan_results.values())
        total_size = sum(item['size'] for items in self.scan_results.values() for item in items)
        
        # 更新每个分类的统计标签
        self._update_category_stats()
        
        # 更新显示
        self.progress_bar['value'] = 100
        self.progress_label.config(text="扫描完成")
        self.stats_label.config(text=f"发现 {total_items} 个项目\n可释放 {self.cleaner.format_size(total_size)}")
        self.status_label.config(text=f"扫描完成，发现 {total_items} 个可清理项目")
        
        # Log completion
        self._append_log(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", 'info')
        self._append_log(f"扫描完成! 发现 {total_items} 个可清理项目", 'success')
        self._append_log(f"可释放空间: {self.cleaner.format_size(total_size)}", 'success')
        
        # 启用清理和预览按钮
        if total_items > 0:
            self.clean_btn.config(state=tk.NORMAL)
            self.preview_btn.config(state=tk.NORMAL)
        
        # 记录日志
        self.log_manager.log_scan_complete(total_items, total_size, 0)
        
        # 更新磁盘信息
        self._update_disk_info()
    
    def _update_category_stats(self):
        """更新每个清理项的统计信息显示"""
        # 先清空所有统计标签
        for label in self.category_stats_labels.values():
            label.config(text="")
        
        # 用于统计每个大分类的汇总数据
        category_totals = {}  # {cat_key: {'count': n, 'size': s}}
        
        # 遍历扫描结果，更新对应的统计标签
        for scan_key, items in self.scan_results.items():
            if scan_key not in self.SCAN_TO_UI_MAPPING:
                continue
            
            cat_key, item_key = self.SCAN_TO_UI_MAPPING[scan_key]
            label_key = (cat_key, item_key)
            
            if label_key not in self.category_stats_labels:
                continue
            
            item_count = len(items)
            item_size = sum(item['size'] for item in items)
            
            if item_count > 0:
                stats_text = f"[{item_count}个文件, {self.cleaner.format_size(item_size)}]"
                self.category_stats_labels[label_key].config(text=stats_text)
                
                # 自动勾选有扫描结果的项
                if cat_key in self.selected_categories and item_key in self.selected_categories[cat_key]:
                    self.selected_categories[cat_key][item_key].set(True)
                
                # 累计到分类总计
                if cat_key not in category_totals:
                    category_totals[cat_key] = {'count': 0, 'size': 0}
                category_totals[cat_key]['count'] += item_count
                category_totals[cat_key]['size'] += item_size
        
        # 更新每个大分类的汇总标签
        for cat_key, totals in category_totals.items():
            total_label_key = (cat_key, '_total')
            if total_label_key in self.category_stats_labels:
                total_text = f"小计: {totals['count']}个文件, {self.cleaner.format_size(totals['size'])}"
                self.category_stats_labels[total_label_key].config(text=total_text)
                
                # 更新全选复选框状态
                if cat_key in self.category_select_all_vars:
                    self.category_select_all_vars[cat_key].set(True)
    
    # ==================== 清理相关 ====================
    
    def _get_selected_scan_items(self):
        """获取用户勾选的分类对应的扫描结果项"""
        # Build reverse mapping: (cat_key, item_key) -> scan_key
        ui_to_scan_mapping = {v: k for k, v in self.SCAN_TO_UI_MAPPING.items()}
        
        selected_items = []
        for cat_key, cat_items in self.selected_categories.items():
            for item_key, var in cat_items.items():
                if var.get():  # If this category item is checked
                    ui_key = (cat_key, item_key)
                    if ui_key in ui_to_scan_mapping:
                        scan_key = ui_to_scan_mapping[ui_key]
                        if scan_key in self.scan_results:
                            selected_items.extend(self.scan_results[scan_key])
        
        return selected_items
    
    def _start_clean(self):
        """开始清理"""
        if not self.scan_results:
            messagebox.showwarning("提示", "请先扫描系统")
            return
        
        # 只收集用户勾选的分类的待清理项
        all_items = self._get_selected_scan_items()
        
        if not all_items:
            messagebox.showinfo("提示", "请勾选需要清理的项目类别")
            return
        
        total_size = sum(item['size'] for item in all_items)
        
        # 确认对话框
        simulate = self.simulate_var.get()
        if simulate:
            msg = f"您选择了模拟模式，将模拟清理 {len(all_items)} 个项目\n总计 {self.cleaner.format_size(total_size)}"
        else:
            msg = f"确定要清理 {len(all_items)} 个项目吗？\n总计 {self.cleaner.format_size(total_size)}\n\n清理后无法恢复，是否确认？"
        
        if not messagebox.askyesno("确认清理", msg):
            return
        
        # 设置清理选项
        self.cleaner.set_options({
            'simulate': simulate,
            'backup': self.backup_var.get()
        })
        
        # 更新UI状态
        self.is_cleaning = True
        self._update_ui_state()
        
        self.progress_bar['value'] = 0
        self.progress_label.config(text="正在清理...")
        self.status_label.config(text="清理中，请勿关闭窗口...")
        
        # Start animation and log
        self._start_animation()
        self._append_log(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", 'info')
        self._append_log(f"开始清理 {len(all_items)} 个项目...", 'warning')
        
        # 记录日志
        self.log_manager.log_clean_start(len(all_items))
        
        # 启动清理线程
        clean_thread = threading.Thread(target=self._clean_thread, args=(all_items,))
        clean_thread.daemon = True
        clean_thread.start()
        
        # 检查队列
        self.after(100, self._check_clean_queue)
    
    def _clean_thread(self, items):
        """清理线程"""
        try:
            def progress_callback(current, total, message):
                self.clean_queue.put(('progress', (current, total, message)))
            
            results = self.cleaner.clean_selected(items, progress_callback=progress_callback)
            self.clean_queue.put(('success', results))
        except Exception as e:
            logger.error(f"清理出错: {e}")
            self.clean_queue.put(('error', str(e)))
    
    def _check_clean_queue(self):
        """检查清理队列"""
        try:
            status, data = self.clean_queue.get_nowait()
            
            if status == 'progress':
                current, total, message = data
                progress = int((current / total) * 100) if total > 0 else 0
                self.progress_bar['value'] = progress
                self.progress_label.config(text=message)
                # Log every 10% or first/last
                if current == 1 or current == total or current % max(1, total // 10) == 0:
                    self._append_log(f"清理进度: {progress}% - {message}", 'info')
                self.after(100, self._check_clean_queue)
            
            elif status == 'success':
                self._on_clean_finished(data)
            
            elif status == 'error':
                self._stop_animation()
                messagebox.showerror("清理错误", f"清理过程中出错: {data}")
                self._reset_ui_state()
        
        except queue.Empty:
            if self.is_cleaning:
                self.after(100, self._check_clean_queue)
    
    def _on_clean_finished(self, results):
        """清理完成处理"""
        self.is_cleaning = False
        self._stop_animation()
        self._reset_ui_state()
        
        freed_space = results.get('freed_space', 0)
        errors = results.get('errors', [])
        success_count = len(results.get('cleaned_items', []))
        
        # 更新显示
        self.progress_bar['value'] = 100
        
        if self.simulate_var.get():
            msg = f"模拟清理完成，可释放空间: {self.cleaner.format_size(freed_space)}"
        else:
            msg = f"清理完成，已释放空间: {self.cleaner.format_size(freed_space)}"
        
        self.progress_label.config(text="清理完成")
        self.status_label.config(text=msg)
        
        # Log completion
        self._append_log(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", 'info')
        if self.simulate_var.get():
            self._append_log(f"模拟清理完成!", 'success')
        else:
            self._append_log(f"清理完成!", 'success')
        self._append_log(f"成功: {success_count} 个项目", 'success')
        self._append_log(f"释放空间: {self.cleaner.format_size(freed_space)}", 'success')
        if errors:
            self._append_log(f"失败: {len(errors)} 个项目", 'error')
        
        # 记录日志
        self.log_manager.log_clean_complete(success_count, len(errors), freed_space, 0)
        
        # 显示错误
        if errors:
            error_details = "\n".join([f"{err['path']}: {err['error']}" for err in errors[:10]])
            if len(errors) > 10:
                error_details += f"\n... 以及 {len(errors) - 10} 个其他错误"
            messagebox.showwarning("清理提示", f"清理过程中发生 {len(errors)} 个错误\n\n{error_details}")
        
        # 显示结果
        result_msg = f"清理完成！\n\n已释放空间: {self.cleaner.format_size(freed_space)}\n成功: {success_count} 个项目\n失败: {len(errors)} 个项目"
        
        if not self.simulate_var.get():
            if messagebox.askyesno("清理完成", result_msg + "\n\n是否重新扫描？"):
                # 清空结果并重新扫描
                self.scan_results = {}
                self.clean_btn.config(state=tk.DISABLED)
                self.preview_btn.config(state=tk.DISABLED)
                self._start_scan()
        else:
            messagebox.showinfo("模拟清理完成", result_msg)
        
        # 更新磁盘信息
        self._update_disk_info()
    
    # ==================== 控制相关 ====================
    
    def _toggle_pause(self):
        """切换暂停状态"""
        if self.cleaner.is_paused():
            self.cleaner.resume()
            self.pause_btn.config(text="暂停")
            self.status_label.config(text="已恢复...")
        else:
            self.cleaner.pause()
            self.pause_btn.config(text="继续")
            self.status_label.config(text="已暂停")
    
    def _cancel_operation(self):
        """取消操作"""
        if messagebox.askyesno("确认取消", "确定要取消当前操作吗？"):
            self.cleaner.cancel()
            self.status_label.config(text="正在取消...")
            self._reset_ui_state()
    
    def _update_ui_state(self):
        """更新UI状态（操作中）"""
        self.scan_btn.config(state=tk.DISABLED)
        self.clean_btn.config(state=tk.DISABLED)
        self.preview_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.cancel_btn.config(state=tk.NORMAL)
    
    def _reset_ui_state(self):
        """重置UI状态"""
        self.is_scanning = False
        self.is_cleaning = False
        self.scan_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED, text="暂停")
        self.cancel_btn.config(state=tk.DISABLED)
    
    # ==================== 其他功能 ====================
    
    def _show_preview(self):
        """显示预览详情"""
        if not self.scan_results:
            messagebox.showinfo("提示", "没有扫描结果可预览")
            return
        
        # 获取用户勾选的分类对应的scan_key
        ui_to_scan_mapping = {v: k for k, v in self.SCAN_TO_UI_MAPPING.items()}
        selected_scan_keys = set()
        for cat_key, cat_items in self.selected_categories.items():
            for item_key, var in cat_items.items():
                if var.get():
                    ui_key = (cat_key, item_key)
                    if ui_key in ui_to_scan_mapping:
                        selected_scan_keys.add(ui_to_scan_mapping[ui_key])
        
        if not selected_scan_keys:
            messagebox.showinfo("提示", "请勾选需要预览的项目类别")
            return
        
        # 创建预览窗口
        preview_window = tk.Toplevel(self)
        preview_window.title("扫描结果预览 - 已勾选项目")
        preview_window.geometry("800x550")
        preview_window.transient(self)
        
        # 顶部统计信息
        stats_frame = ttk.Frame(preview_window, padding="10")
        stats_frame.pack(fill=tk.X)
        
        selected_items = self._get_selected_scan_items()
        total_count = len(selected_items)
        total_size = sum(item['size'] for item in selected_items)
        
        stats_label = ttk.Label(stats_frame, 
                               text=f"已勾选: {total_count} 个文件，共计 {self.cleaner.format_size(total_size)}",
                               font=('Microsoft YaHei UI', 10, 'bold'),
                               foreground='#1976D2')
        stats_label.pack(side=tk.LEFT)
        
        ttk.Separator(preview_window, orient='horizontal').pack(fill=tk.X)
        
        # 创建Treeview
        tree_frame = ttk.Frame(preview_window)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ("name", "size", "path")
        tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings")
        
        tree.heading("name", text="项目")
        tree.heading("size", text="大小")
        tree.heading("path", text="路径")
        
        tree.column("#0", width=50)
        tree.column("name", width=150)
        tree.column("size", width=100)
        tree.column("path", width=480)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 填充数据
        category_names = {
            'temp': "临时文件",
            'recycle': "回收站",
            'cache': "浏览器缓存",
            'logs': "系统日志",
            'updates': "Windows更新缓存",
            'thumbnails': "缩略图缓存",
            'prefetch': "预读取文件",
            'old_windows': "旧Windows文件",
            'error_reports': "错误报告",
            'memory_dumps': "内存转储文件",
            'empty_folders': "空文件夹",
            'large_files': "大文件",
            'installer_cache': "安装程序缓存",
            'delivery_opt': "传递优化缓存",
            'app_cache': "应用程序缓存",
            # Full disk scan categories
            'junk_tmp': "[全盘] .tmp临时文件",
            'junk_cache': "[全盘] .cache缓存文件",
            'junk_msp': "[全盘] .msp补丁文件",
            'junk_bak': "[全盘] 备份文件",
            'junk_log': "[全盘] 日志文件"
        }
        
        # 只显示勾选的分类
        for category, items in self.scan_results.items():
            if not items or category not in selected_scan_keys:
                continue
            
            category_size = sum(item['size'] for item in items)
            category_name = category_names.get(category, category)
            
            cat_id = tree.insert("", "end", text="📁", 
                                values=(f"{category_name} [{len(items)}个]", 
                                       self.cleaner.format_size(category_size), ""))
            
            for item in items:
                name = os.path.basename(item['path'])
                tree.insert(cat_id, "end", text="📄",
                           values=(name, self.cleaner.format_size(item['size']), item['path']))
        
        # 展开所有
        for item in tree.get_children():
            tree.item(item, open=True)
    
    def _export_log(self):
        """导出日志"""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=f"clean_log_{datetime.datetime.now().strftime('%Y%m%d')}.txt"
        )
        
        if filepath:
            result = self.log_manager.export_log(filepath)
            if result:
                messagebox.showinfo("导出成功", f"日志已导出到:\n{result}")
            else:
                messagebox.showerror("导出失败", "无法导出日志文件")
    
    def _open_backup_manager(self):
        """打开备份管理窗口"""
        _get_backup_manager_window()(self, self.cleaner)
    
    # ==================== 系统工具相关 ====================
    
    def _open_disk_cleanup(self):
        """打开Windows磁盘清理工具"""
        drives = self._get_selected_drives()
        drive = drives[0] if drives else 'C'
        
        result = self.advanced_cleaner.open_disk_cleanup(drive)
        if result['success']:
            self.status_label.config(text=result['message'])
        else:
            messagebox.showerror("错误", result['message'])
    
    def _open_storage_settings(self):
        """打开Windows存储设置"""
        result = self.advanced_cleaner.open_storage_settings()
        if result['success']:
            self.status_label.config(text=result['message'])
        else:
            messagebox.showerror("错误", result['message'])
    
    def _open_disk_analyzer(self):
        """打开磁盘分析工具"""
        result = self.advanced_cleaner.open_disk_analyzer()
        if result['success']:
            self.status_label.config(text=result['message'])
            if result.get('tool') == 'Explorer':
                messagebox.showinfo("提示", 
                    "未找到SpaceSniffer或WizTree，已打开资源管理器。\n\n"
                    "建议下载SpaceSniffer获得更好的磁盘分析体验：\n"
                    "https://www.intuitech.net/spacesniffer/")
        else:
            messagebox.showerror("错误", result['message'])
    
    def _optimize_memory(self):
        """优化系统内存"""
        if messagebox.askyesno("内存优化", 
                              "将清理系统内存缓存，释放未使用的内存。\n"
                              "建议先保存所有未保存的工作。\n\n是否继续？"):
            self.status_label.config(text="正在优化内存...")
            self.update()
            
            # Run in thread to avoid UI freeze
            def do_optimize():
                result = self.advanced_cleaner.optimize_memory()
                self.after(0, lambda: self._on_memory_optimized(result))
            
            threading.Thread(target=do_optimize, daemon=True).start()
    
    def _on_memory_optimized(self, result):
        """内存优化完成回调"""
        if result['success']:
            self.status_label.config(text=result['message'])
            messagebox.showinfo("内存优化", 
                f"内存优化完成！\n\n"
                f"优化前可用内存: {result['before_mb']:.1f} MB\n"
                f"优化后可用内存: {result['after_mb']:.1f} MB\n"
                f"释放内存: {result['freed_mb']:.1f} MB")
        else:
            self.status_label.config(text="内存优化失败")
            messagebox.showerror("错误", result['message'])
    
    def _delete_restore_points(self):
        """删除系统还原点"""
        # Check admin privileges
        if not self.advanced_cleaner.is_admin():
            messagebox.showwarning("权限不足", 
                "删除系统还原点需要管理员权限。\n\n"
                "请右键点击程序，选择\"以管理员身份运行\"。")
            return
        
        # Get restore points info
        info = self.advanced_cleaner.get_restore_points_info()
        
        if info.get('error'):
            messagebox.showerror("错误", f"无法获取还原点信息: {info['error']}")
            return
        
        if info['count'] == 0:
            messagebox.showinfo("提示", "没有找到系统还原点。")
            return
        
        # Confirm deletion
        if messagebox.askyesno("确认删除", 
                              f"检测到 {info['count']} 个系统还原点。\n\n"
                              "⚠️ 警告：删除还原点后将无法恢复系统到之前的状态！\n"
                              "此操作不可撤销，请确保已做好备份。\n\n"
                              "确定要删除所有系统还原点吗？",
                              icon='warning'):
            # Second confirmation
            if messagebox.askyesno("二次确认", 
                                  "这是最后一次确认！\n\n"
                                  "删除后，如果系统出现问题，您将无法使用还原点恢复。\n\n"
                                  "真的要继续吗？",
                                  icon='warning'):
                self.status_label.config(text="正在删除系统还原点...")
                self.update()
                
                result = self.advanced_cleaner.delete_restore_points()
                
                if result['success']:
                    self.status_label.config(text="系统还原点已删除")
                    messagebox.showinfo("完成", result['message'])
                else:
                    self.status_label.config(text="删除还原点失败")
                    messagebox.showerror("错误", result['message'])
    
    def _manage_custom_paths(self):
        """管理自定义清理路径"""
        CustomPathsWindow(self, self.advanced_cleaner)


class CustomPathsWindow(tk.Toplevel):
    """自定义清理路径管理窗口"""
    
    def __init__(self, parent, advanced_cleaner):
        super().__init__(parent)
        self.advanced_cleaner = advanced_cleaner
        
        self.title("自定义清理路径管理")
        self.geometry("600x400")
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
        self._load_paths()
    
    def _create_widgets(self):
        """创建界面组件"""
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Description label
        desc_label = ttk.Label(main_frame, 
            text="添加需要定期清理的自定义文件夹或文件路径。\n"
                 "这些路径会在扫描时一并检测，清理时一并删除。",
            font=('Microsoft YaHei UI', 9))
        desc_label.pack(fill=tk.X, pady=(0, 10))
        
        # Path list frame
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Listbox with scrollbar
        self.path_listbox = tk.Listbox(list_frame, font=('Microsoft YaHei UI', 9))
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, 
                                  command=self.path_listbox.yview)
        self.path_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.path_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons frame
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        add_file_btn = ttk.Button(btn_frame, text="添加文件", 
                                  command=self._add_file)
        add_file_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        add_folder_btn = ttk.Button(btn_frame, text="添加文件夹", 
                                    command=self._add_folder)
        add_folder_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        remove_btn = ttk.Button(btn_frame, text="删除选中", 
                               command=self._remove_selected)
        remove_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Close button
        close_btn = ttk.Button(btn_frame, text="关闭", 
                              command=self.destroy)
        close_btn.pack(side=tk.RIGHT)
    
    def _load_paths(self):
        """加载已保存的路径"""
        self.path_listbox.delete(0, tk.END)
        paths = self.advanced_cleaner.get_custom_paths()
        for path in paths:
            self.path_listbox.insert(tk.END, path)
    
    def _add_file(self):
        """添加文件路径"""
        filepath = filedialog.askopenfilename(
            title="选择要添加的文件",
            filetypes=[("所有文件", "*.*")]
        )
        if filepath:
            if self.advanced_cleaner.add_custom_path(filepath):
                self._load_paths()
            else:
                messagebox.showerror("错误", "无法添加该路径")
    
    def _add_folder(self):
        """添加文件夹路径"""
        folderpath = filedialog.askdirectory(title="选择要添加的文件夹")
        if folderpath:
            if self.advanced_cleaner.add_custom_path(folderpath):
                self._load_paths()
            else:
                messagebox.showerror("错误", "无法添加该路径")
    
    def _remove_selected(self):
        """删除选中的路径"""
        selection = self.path_listbox.curselection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要删除的路径")
            return
        
        path = self.path_listbox.get(selection[0])
        if messagebox.askyesno("确认删除", f"确定要从列表中删除这个路径吗？\n\n{path}"):
            if self.advanced_cleaner.remove_custom_path(path):
                self._load_paths()
            else:
                messagebox.showerror("错误", "无法删除该路径")


# 导入datetime模块
import datetime


def main():
    """应用程序入口点"""
    logger.info(f"启动 {APP_NAME} v{VERSION}")
    
    app = LightSpeedCleanerApp()
    app.mainloop()
    
    logger.info(f"{APP_NAME} 已退出")


if __name__ == "__main__":
    main()

