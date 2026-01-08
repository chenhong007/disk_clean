#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 日志管理模块
"""

import os
import sys
import datetime
import logging
from config import APP_NAME, VERSION


class LogManager:
    """日志管理器"""
    
    def __init__(self):
        """初始化日志管理器"""
        self.log_dir = self._get_log_directory()
        self.current_log_file = None
        self.entries = []
        
        # 确保日志目录存在
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir, exist_ok=True)
        
        # 配置Python logging
        self._setup_logging()
    
    def _get_log_directory(self):
        """
        获取日志目录（EXE同目录或脚本同目录）
        
        Returns:
            str: 日志目录路径
        """
        # 获取可执行文件或脚本所在目录
        if getattr(sys, 'frozen', False):
            # PyInstaller打包后
            base_dir = os.path.dirname(sys.executable)
        else:
            # 开发环境
            base_dir = os.path.dirname(os.path.abspath(__file__))
        
        return base_dir
    
    def _setup_logging(self):
        """配置Python logging模块"""
        log_file = self._get_log_filename()
        
        # 配置根日志记录器
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger('LightSpeedCleaner')
        self.current_log_file = log_file
    
    def _get_log_filename(self):
        """
        获取当前日志文件名（按日期命名）
        
        Returns:
            str: 日志文件完整路径
        """
        today = datetime.datetime.now().strftime('%Y%m%d')
        filename = f"clean_log_{today}.txt"
        return os.path.join(self.log_dir, filename)
    
    def log_scan_start(self, drives, categories):
        """
        记录扫描开始
        
        Args:
            drives: 扫描的盘符列表
            categories: 扫描的清理类别
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'scan_start',
            'drives': drives,
            'categories': categories
        }
        self.entries.append(entry)
        
        drives_str = ', '.join(drives)
        self.logger.info(f"开始扫描 - 盘符: {drives_str}, 类别: {len(categories)}个")
    
    def log_scan_result(self, category, item_count, total_size):
        """
        记录扫描结果
        
        Args:
            category: 清理类别
            item_count: 项目数量
            total_size: 总大小（字节）
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'scan_result',
            'category': category,
            'item_count': item_count,
            'total_size': total_size
        }
        self.entries.append(entry)
        
        size_str = self._format_size(total_size)
        self.logger.info(f"扫描结果 - {category}: {item_count}个项目, {size_str}")
    
    def log_scan_complete(self, total_items, total_size, duration):
        """
        记录扫描完成
        
        Args:
            total_items: 总项目数
            total_size: 总大小（字节）
            duration: 耗时（秒）
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'scan_complete',
            'total_items': total_items,
            'total_size': total_size,
            'duration': duration
        }
        self.entries.append(entry)
        
        size_str = self._format_size(total_size)
        self.logger.info(f"扫描完成 - 共{total_items}个项目, {size_str}, 耗时{duration:.2f}秒")
    
    def log_clean_start(self, items_count):
        """
        记录清理开始
        
        Args:
            items_count: 待清理项目数
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'clean_start',
            'items_count': items_count
        }
        self.entries.append(entry)
        
        self.logger.info(f"开始清理 - 共{items_count}个项目")
    
    def log_clean_item(self, path, size, success, error=None):
        """
        记录单个清理项
        
        Args:
            path: 文件/目录路径
            size: 大小（字节）
            success: 是否成功
            error: 错误信息（如果失败）
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'clean_item',
            'path': path,
            'size': size,
            'success': success,
            'error': error
        }
        self.entries.append(entry)
        
        size_str = self._format_size(size)
        if success:
            self.logger.info(f"已清理: {path} ({size_str})")
        else:
            self.logger.warning(f"清理失败: {path} - {error}")
    
    def log_clean_complete(self, success_count, fail_count, freed_space, duration):
        """
        记录清理完成
        
        Args:
            success_count: 成功数量
            fail_count: 失败数量
            freed_space: 释放空间（字节）
            duration: 耗时（秒）
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'clean_complete',
            'success_count': success_count,
            'fail_count': fail_count,
            'freed_space': freed_space,
            'duration': duration
        }
        self.entries.append(entry)
        
        size_str = self._format_size(freed_space)
        self.logger.info(
            f"清理完成 - 成功{success_count}个, 失败{fail_count}个, "
            f"释放{size_str}, 耗时{duration:.2f}秒"
        )
    
    def log_error(self, message, exception=None):
        """
        记录错误
        
        Args:
            message: 错误消息
            exception: 异常对象
        """
        entry = {
            'time': datetime.datetime.now(),
            'type': 'error',
            'message': message,
            'exception': str(exception) if exception else None
        }
        self.entries.append(entry)
        
        if exception:
            self.logger.error(f"{message}: {exception}")
        else:
            self.logger.error(message)
    
    def export_log(self, filepath=None):
        """
        导出日志到文件
        
        Args:
            filepath: 导出路径，默认使用当前日志文件
            
        Returns:
            str: 导出文件路径
        """
        if filepath is None:
            filepath = self._get_log_filename()
        
        try:
            with open(filepath, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*60}\n")
                f.write(f"{APP_NAME} v{VERSION} - 日志导出\n")
                f.write(f"导出时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*60}\n\n")
                
                for entry in self.entries:
                    time_str = entry['time'].strftime('%Y-%m-%d %H:%M:%S')
                    entry_type = entry['type']
                    
                    if entry_type == 'scan_start':
                        f.write(f"[{time_str}] 扫描开始\n")
                        f.write(f"  盘符: {', '.join(entry['drives'])}\n")
                        f.write(f"  类别数: {len(entry['categories'])}\n")
                    
                    elif entry_type == 'scan_result':
                        size_str = self._format_size(entry['total_size'])
                        f.write(f"[{time_str}] 扫描结果 - {entry['category']}\n")
                        f.write(f"  项目数: {entry['item_count']}, 大小: {size_str}\n")
                    
                    elif entry_type == 'scan_complete':
                        size_str = self._format_size(entry['total_size'])
                        f.write(f"[{time_str}] 扫描完成\n")
                        f.write(f"  总项目: {entry['total_items']}, 总大小: {size_str}\n")
                        f.write(f"  耗时: {entry['duration']:.2f}秒\n")
                    
                    elif entry_type == 'clean_start':
                        f.write(f"[{time_str}] 清理开始\n")
                        f.write(f"  待清理项目: {entry['items_count']}\n")
                    
                    elif entry_type == 'clean_item':
                        size_str = self._format_size(entry['size'])
                        status = "成功" if entry['success'] else "失败"
                        f.write(f"[{time_str}] 清理{status}: {entry['path']}\n")
                        f.write(f"  大小: {size_str}\n")
                        if entry['error']:
                            f.write(f"  原因: {entry['error']}\n")
                    
                    elif entry_type == 'clean_complete':
                        size_str = self._format_size(entry['freed_space'])
                        f.write(f"[{time_str}] 清理完成\n")
                        f.write(f"  成功: {entry['success_count']}, 失败: {entry['fail_count']}\n")
                        f.write(f"  释放空间: {size_str}, 耗时: {entry['duration']:.2f}秒\n")
                    
                    elif entry_type == 'error':
                        f.write(f"[{time_str}] 错误: {entry['message']}\n")
                        if entry['exception']:
                            f.write(f"  异常: {entry['exception']}\n")
                    
                    f.write("\n")
            
            return filepath
        
        except Exception as e:
            self.logger.error(f"导出日志失败: {e}")
            return None
    
    def get_current_log_file(self):
        """
        获取当前日志文件路径
        
        Returns:
            str: 当前日志文件路径
        """
        return self.current_log_file
    
    def clear_entries(self):
        """清空日志条目缓存"""
        self.entries = []
    
    @staticmethod
    def _format_size(size_bytes):
        """
        格式化文件大小
        
        Args:
            size_bytes: 字节数
            
        Returns:
            str: 格式化后的大小字符串
        """
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 ** 3:
            return f"{size_bytes / (1024 ** 2):.2f} MB"
        else:
            return f"{size_bytes / (1024 ** 3):.2f} GB"

