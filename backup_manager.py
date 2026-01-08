#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 备份管理模块
"""

import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import logging
import datetime

logger = logging.getLogger('LightSpeedCleaner.BackupManager')


class BackupManagerWindow(tk.Toplevel):
    """备份管理窗口"""
    
    def __init__(self, parent, cleaner):
        super().__init__(parent)
        self.title("备份管理")
        self.geometry("700x500")
        self.minsize(700, 500)
        self.transient(parent)
        self.grab_set()
        
        self.parent = parent
        self.cleaner = cleaner
        
        self._create_widgets()
        self._refresh_backup_list()
    
    def _create_widgets(self):
        """创建界面组件"""
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 备份信息区域
        info_frame = ttk.LabelFrame(main_frame, text="备份信息", padding="5")
        info_frame.pack(fill=tk.X, pady=5)
        
        self.backup_dir_label = ttk.Label(info_frame, text="备份目录: ")
        self.backup_dir_label.pack(anchor=tk.W)
        
        self.backup_count_label = ttk.Label(info_frame, text="备份数量: ")
        self.backup_count_label.pack(anchor=tk.W)
        
        self.backup_size_label = ttk.Label(info_frame, text="备份总大小: ")
        self.backup_size_label.pack(anchor=tk.W)
        
        # 备份设置区域
        settings_frame = ttk.LabelFrame(main_frame, text="备份设置", padding="5")
        settings_frame.pack(fill=tk.X, pady=5)
        
        # 备份目录设置
        dir_frame = ttk.Frame(settings_frame)
        dir_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(dir_frame, text="备份目录:").pack(side=tk.LEFT, padx=5)
        self.backup_dir_entry = ttk.Entry(dir_frame, width=40)
        self.backup_dir_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.browse_button = ttk.Button(dir_frame, text="浏览...", command=self._browse_backup_dir)
        self.browse_button.pack(side=tk.LEFT, padx=5)
        
        self.apply_button = ttk.Button(dir_frame, text="应用", command=self._apply_backup_dir)
        self.apply_button.pack(side=tk.LEFT, padx=5)
        
        # 备份限制设置
        limit_frame = ttk.Frame(settings_frame)
        limit_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(limit_frame, text="最大备份数量:").pack(side=tk.LEFT, padx=5)
        self.max_backups_var = tk.StringVar(value="5")
        self.max_backups_entry = ttk.Entry(limit_frame, width=5, textvariable=self.max_backups_var)
        self.max_backups_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(limit_frame, text="最大备份大小(MB):").pack(side=tk.LEFT, padx=5)
        self.max_backup_size_var = tk.StringVar(value="1024")
        self.max_backup_size_entry = ttk.Entry(limit_frame, width=10, textvariable=self.max_backup_size_var)
        self.max_backup_size_entry.pack(side=tk.LEFT, padx=5)
        
        self.apply_limits_button = ttk.Button(limit_frame, text="应用限制", command=self._apply_backup_limits)
        self.apply_limits_button.pack(side=tk.LEFT, padx=5)
        
        # 备份列表区域
        list_frame = ttk.LabelFrame(main_frame, text="备份列表", padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建Treeview
        columns = ("name", "time", "size")
        self.backup_tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        
        self.backup_tree.heading("name", text="备份名称")
        self.backup_tree.heading("time", text="备份时间")
        self.backup_tree.heading("size", text="大小")
        
        self.backup_tree.column("name", width=200)
        self.backup_tree.column("time", width=150)
        self.backup_tree.column("size", width=100)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.backup_tree.yview)
        self.backup_tree.configure(yscrollcommand=scrollbar.set)
        
        self.backup_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 操作按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=5)
        
        self.refresh_button = ttk.Button(button_frame, text="刷新", command=self._refresh_backup_list)
        self.refresh_button.pack(side=tk.LEFT, padx=5)
        
        self.restore_button = ttk.Button(button_frame, text="恢复选中的备份", command=self._restore_backup)
        self.restore_button.pack(side=tk.LEFT, padx=5)
        
        self.delete_button = ttk.Button(button_frame, text="删除选中的备份", command=self._delete_backup)
        self.delete_button.pack(side=tk.LEFT, padx=5)
        
        self.clean_button = ttk.Button(button_frame, text="清理旧备份", command=self._clean_old_backups)
        self.clean_button.pack(side=tk.LEFT, padx=5)
        
        self.close_button = ttk.Button(button_frame, text="关闭", command=self.destroy)
        self.close_button.pack(side=tk.RIGHT, padx=5)
    
    def _refresh_backup_list(self):
        """刷新备份列表"""
        # 清空列表
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)
        
        # 更新备份信息
        backup_dir = self.cleaner.backup_dir
        self.backup_dir_label.config(text=f"备份目录: {backup_dir}")
        
        # 更新输入框
        self.backup_dir_entry.delete(0, tk.END)
        self.backup_dir_entry.insert(0, backup_dir)
        
        self.max_backups_var.set(str(self.cleaner.max_backups))
        self.max_backup_size_var.set(str(int(self.cleaner.max_backup_size / (1024 * 1024))))
        
        if not os.path.exists(backup_dir):
            self.backup_count_label.config(text="备份数量: 0")
            self.backup_size_label.config(text="备份总大小: 0 B")
            return
        
        # 获取备份列表
        backups = []
        total_size = 0
        
        for item in os.listdir(backup_dir):
            item_path = os.path.join(backup_dir, item)
            if os.path.isdir(item_path):
                # 计算大小
                backup_size = 0
                for root, _, files in os.walk(item_path):
                    for file in files:
                        try:
                            file_path = os.path.join(root, file)
                            if os.path.isfile(file_path):
                                backup_size += os.path.getsize(file_path)
                        except (PermissionError, FileNotFoundError):
                            pass
                
                # 解析时间
                try:
                    backup_time = datetime.datetime.strptime(item, '%Y%m%d_%H%M%S')
                    backup_time_str = backup_time.strftime('%Y-%m-%d %H:%M:%S')
                except ValueError:
                    backup_time = datetime.datetime.fromtimestamp(os.path.getctime(item_path))
                    backup_time_str = backup_time.strftime('%Y-%m-%d %H:%M:%S')
                
                backups.append({
                    'name': item,
                    'path': item_path,
                    'size': backup_size,
                    'time': backup_time_str,
                    'timestamp': backup_time.timestamp()
                })
                total_size += backup_size
        
        # 按时间排序
        backups.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # 更新标签
        self.backup_count_label.config(text=f"备份数量: {len(backups)}")
        self.backup_size_label.config(text=f"备份总大小: {self._format_size(total_size)}")
        
        # 填充列表
        for backup in backups:
            self.backup_tree.insert(
                "", "end",
                values=(backup['name'], backup['time'], self._format_size(backup['size'])),
                tags=(backup['path'],)
            )
    
    def _browse_backup_dir(self):
        """浏览选择备份目录"""
        backup_dir = filedialog.askdirectory(
            title="选择备份目录",
            initialdir=self.cleaner.backup_dir
        )
        
        if backup_dir:
            self.backup_dir_entry.delete(0, tk.END)
            self.backup_dir_entry.insert(0, backup_dir)
    
    def _apply_backup_dir(self):
        """应用备份目录设置"""
        new_backup_dir = self.backup_dir_entry.get().strip()
        
        if not new_backup_dir:
            messagebox.showerror("错误", "备份目录不能为空", parent=self)
            return
        
        try:
            os.makedirs(new_backup_dir, exist_ok=True)
            self.cleaner.set_options({'backup_dir': new_backup_dir})
            messagebox.showinfo("成功", f"备份目录已设置为:\n{new_backup_dir}", parent=self)
            self._refresh_backup_list()
        except Exception as e:
            messagebox.showerror("错误", f"设置备份目录失败: {e}", parent=self)
    
    def _apply_backup_limits(self):
        """应用备份限制设置"""
        try:
            max_backups = int(self.max_backups_var.get())
            max_backup_size_mb = int(self.max_backup_size_var.get())
            
            if max_backups <= 0:
                messagebox.showerror("错误", "最大备份数量必须大于0", parent=self)
                return
            
            if max_backup_size_mb <= 0:
                messagebox.showerror("错误", "最大备份大小必须大于0", parent=self)
                return
            
            max_backup_size = max_backup_size_mb * 1024 * 1024
            
            self.cleaner.set_options({
                'max_backups': max_backups,
                'max_backup_size': max_backup_size
            })
            
            messagebox.showinfo("成功", 
                              f"备份限制已设置为:\n最多{max_backups}个备份\n总大小不超过{max_backup_size_mb}MB", 
                              parent=self)
            self._refresh_backup_list()
        except ValueError:
            messagebox.showerror("错误", "请输入有效的数字", parent=self)
    
    def _restore_backup(self):
        """恢复选中的备份"""
        selected_items = self.backup_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要恢复的备份", parent=self)
            return
        
        selected_item = selected_items[0]
        backup_path = self.backup_tree.item(selected_item, "tags")[0]
        
        if not messagebox.askyesno("确认恢复", 
                                   "恢复备份将覆盖当前文件，确定要继续吗？", 
                                   parent=self):
            return
        
        try:
            # 简单的恢复逻辑
            restored_count = 0
            for root, _, files in os.walk(backup_path):
                for file in files:
                    try:
                        backup_file_path = os.path.join(root, file)
                        rel_path = os.path.relpath(backup_file_path, backup_path)
                        original_file_path = os.path.join('C:\\', rel_path)
                        
                        os.makedirs(os.path.dirname(original_file_path), exist_ok=True)
                        shutil.copy2(backup_file_path, original_file_path)
                        restored_count += 1
                    except Exception as e:
                        logger.error(f"恢复文件失败: {e}")
            
            messagebox.showinfo("成功", f"备份恢复完成，共恢复 {restored_count} 个文件", parent=self)
        except Exception as e:
            messagebox.showerror("错误", f"备份恢复失败: {e}", parent=self)
    
    def _delete_backup(self):
        """删除选中的备份"""
        selected_items = self.backup_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要删除的备份", parent=self)
            return
        
        selected_item = selected_items[0]
        backup_path = self.backup_tree.item(selected_item, "tags")[0]
        
        if not messagebox.askyesno("确认删除", 
                                   "确定要删除选中的备份吗？此操作无法撤销！", 
                                   parent=self):
            return
        
        try:
            shutil.rmtree(backup_path)
            messagebox.showinfo("成功", "备份删除成功", parent=self)
            self._refresh_backup_list()
        except Exception as e:
            messagebox.showerror("错误", f"删除备份失败: {e}", parent=self)
    
    def _clean_old_backups(self):
        """清理旧备份"""
        if not messagebox.askyesno("确认清理", 
                                   "确定要清理旧备份吗？此操作将根据设置的限制删除最旧的备份！", 
                                   parent=self):
            return
        
        try:
            self.cleaner._clean_old_backups()
            messagebox.showinfo("成功", "旧备份清理成功", parent=self)
            self._refresh_backup_list()
        except Exception as e:
            messagebox.showerror("错误", f"旧备份清理失败: {e}", parent=self)
    
    @staticmethod
    def _format_size(size_bytes):
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 ** 3:
            return f"{size_bytes / (1024 ** 2):.2f} MB"
        else:
            return f"{size_bytes / (1024 ** 3):.2f} GB"

