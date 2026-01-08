#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 核心清理逻辑
"""

import os
import shutil
import tempfile
import glob
import logging
import datetime
import ctypes
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import (
    SAFE_PATHS, CLEANABLE_FILE_TYPES, DEFAULT_CONFIG,
    FULL_DISK_SCAN_EXTENSIONS, FULL_DISK_SCAN_EXCLUDE_DIRS
)

logger = logging.getLogger('LightSpeedCleaner.CleanerLogic')


class CleanerLogic:
    """清理逻辑核心类"""
    
    def __init__(self):
        """初始化清理器"""
        self.options = {
            'simulate': DEFAULT_CONFIG['simulate_mode'],
            'backup': DEFAULT_CONFIG['backup_files']
        }
        
        # 安全路径列表
        self.safe_paths = self._build_safe_paths()
        
        # 默认备份目录
        self.backup_dir = self._get_default_backup_dir()
        
        # 备份限制
        self.max_backups = DEFAULT_CONFIG['max_backups']
        self.max_backup_size = DEFAULT_CONFIG['max_backup_size']
        
        # 大文件阈值
        self.large_file_threshold = DEFAULT_CONFIG['large_file_threshold']
        
        # 控制标志
        self._cancel_flag = False
        self._pause_flag = False
        self._pause_event = threading.Event()
        self._pause_event.set()  # 初始未暂停
        
        # 确保备份目录存在
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir, exist_ok=True)
    
    def _build_safe_paths(self):
        """构建安全路径列表"""
        safe_paths = []
        for pattern in SAFE_PATHS:
            # 将通配符模式转换为实际路径
            if '*' in pattern:
                # 处理包含通配符的路径
                base_pattern = pattern.replace('/', '\\')
                safe_paths.append(base_pattern)
            else:
                # 普通路径，为每个可能的盘符添加
                safe_paths.append(pattern.replace('/', '\\'))
        return safe_paths
    
    def _get_default_backup_dir(self):
        """获取默认备份目录"""
        default_backup_dir = os.path.join(tempfile.gettempdir(), 'LightSpeedCleaner_Backup')
        
        try:
            import string
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    if letter.upper() != 'C' and os.path.exists(f"{letter}:\\"):
                        default_backup_dir = os.path.join(f"{letter}:\\", 'LightSpeedCleaner_Backup')
                        break
                bitmask >>= 1
        except Exception as e:
            logger.warning(f"无法获取非C盘作为备份位置: {e}")
        
        return default_backup_dir
    
    def set_options(self, options):
        """设置选项"""
        self.options.update(options)
        
        if 'backup_dir' in options and options['backup_dir']:
            self.backup_dir = options['backup_dir']
            if not os.path.exists(self.backup_dir):
                os.makedirs(self.backup_dir, exist_ok=True)
        
        if 'max_backups' in options:
            self.max_backups = options['max_backups']
        if 'max_backup_size' in options:
            self.max_backup_size = options['max_backup_size']
        if 'large_file_threshold' in options:
            self.large_file_threshold = options['large_file_threshold']
    
    def get_disk_info(self, drive_letter='C'):
        """获取磁盘信息"""
        try:
            drive_path = f"{drive_letter}:\\"
            free_bytes = ctypes.c_ulonglong(0)
            total_bytes = ctypes.c_ulonglong(0)
            
            ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                ctypes.c_wchar_p(drive_path),
                None,
                ctypes.pointer(total_bytes),
                ctypes.pointer(free_bytes)
            )
            
            total = total_bytes.value / (1024 ** 3)
            free = free_bytes.value / (1024 ** 3)
            used = total - free
            percent = (used / total) * 100 if total > 0 else 0
            
            return {
                'drive': drive_letter,
                'total': total,
                'used': used,
                'free': free,
                'percent': round(percent, 1)
            }
        except Exception as e:
            logger.error(f"获取磁盘信息失败: {e}")
            return {'drive': drive_letter, 'total': 0, 'used': 0, 'free': 0, 'percent': 0}
    
    # ==================== 控制方法 ====================
    
    def cancel(self):
        """取消扫描/清理"""
        self._cancel_flag = True
        self._pause_event.set()  # 确保不会卡在暂停状态
    
    def pause(self):
        """暂停扫描/清理"""
        self._pause_flag = True
        self._pause_event.clear()
    
    def resume(self):
        """恢复扫描/清理"""
        self._pause_flag = False
        self._pause_event.set()
    
    def reset_flags(self):
        """重置控制标志"""
        self._cancel_flag = False
        self._pause_flag = False
        self._pause_event.set()
    
    def is_cancelled(self):
        """是否已取消"""
        return self._cancel_flag
    
    def is_paused(self):
        """是否已暂停"""
        return self._pause_flag
    
    def _check_pause(self):
        """检查暂停状态，如果暂停则等待"""
        self._pause_event.wait()
    
    # ==================== 扫描方法 ====================
    
    def scan_system(self, drives=None, categories=None, progress_callback=None, category_callback=None):
        """
        扫描系统中可清理的文件
        
        Args:
            drives: 要扫描的盘符列表，默认['C']
            categories: 要扫描的清理项类别
            progress_callback: 进度回调函数 callback(current, total, message)
            category_callback: 类别完成回调函数 callback(category_key, items) - 每完成一个类别调用
        """
        self.reset_flags()
        
        if drives is None:
            drives = ['C']
        
        logger.info(f"开始扫描系统，盘符: {drives}")
        
        results = {
            'temp': [],
            'recycle': [],
            'cache': [],
            'logs': [],
            'updates': [],
            'thumbnails': [],
            'prefetch': [],
            'old_windows': [],
            'error_reports': [],
            'memory_dumps': [],
            'empty_folders': [],
            'large_files': [],
            'installer_cache': [],
            'delivery_opt': [],
            'app_cache': [],
            # Full disk scan results
            'junk_tmp': [],
            'junk_cache': [],
            'junk_msp': [],
            'junk_bak': [],
            'junk_log': [],
        }
        
        # 定义扫描任务
        scan_tasks = [
            ('temp', self._scan_temp_files),
            ('recycle', self._scan_recycle_bin),
            ('cache', self._scan_browser_cache),
            ('logs', self._scan_system_logs),
            ('updates', self._scan_windows_updates),
            ('thumbnails', self._scan_thumbnails_cache),
            ('prefetch', self._scan_prefetch),
            ('old_windows', self._scan_old_windows),
            ('error_reports', self._scan_error_reports),
            ('memory_dumps', self._scan_memory_dumps),
            ('app_cache', self._scan_app_cache),
            ('installer_cache', self._scan_installer_cache),
            ('delivery_opt', self._scan_delivery_optimization),
        ]
        
        # +2 for empty folders and large files, +5 for full disk scan types
        total_tasks = len(scan_tasks) * len(drives) + 2 + 5
        current_task = 0
        
        # 按盘符扫描
        for drive in drives:
            if self._cancel_flag:
                break
            
            for task_name, task_func in scan_tasks:
                if self._cancel_flag:
                    break
                
                self._check_pause()
                
                current_task += 1
                if progress_callback:
                    progress_callback(current_task, total_tasks, f"扫描 {drive}: {task_name}")
                
                try:
                    task_func(results, drive)
                    # Notify category update in real-time
                    if category_callback and results.get(task_name):
                        category_callback(task_name, results[task_name])
                except Exception as e:
                    logger.error(f"扫描任务 {task_name} 失败: {e}")
        
        # 全盘扫描垃圾文件（.tmp/.cache/.msp等）
        full_disk_types = ['junk_tmp', 'junk_cache', 'junk_msp', 'junk_bak', 'junk_log']
        full_disk_names = {
            'junk_tmp': '.tmp临时文件',
            'junk_cache': '.cache缓存文件', 
            'junk_msp': '.msp补丁文件',
            'junk_bak': '备份文件',
            'junk_log': '日志文件'
        }
        
        for junk_type in full_disk_types:
            if self._cancel_flag:
                break
            
            self._check_pause()
            current_task += 1
            if progress_callback:
                progress_callback(current_task, total_tasks, f"全盘扫描: {full_disk_names[junk_type]}")
            
            try:
                self._scan_full_disk_by_type(results, drives, junk_type)
                # Notify category update in real-time
                if category_callback and results.get(junk_type):
                    category_callback(junk_type, results[junk_type])
            except Exception as e:
                logger.error(f"全盘扫描 {junk_type} 失败: {e}")
        
        # 扫描空文件夹（针对所有选中盘符）
        if not self._cancel_flag:
            self._check_pause()
            current_task += 1
            if progress_callback:
                progress_callback(current_task, total_tasks, "扫描空文件夹")
            self._scan_empty_folders(results, drives)
            # Notify category update in real-time
            if category_callback and results.get('empty_folders'):
                category_callback('empty_folders', results['empty_folders'])
        
        # 扫描大文件（针对所有选中盘符）
        if not self._cancel_flag:
            self._check_pause()
            current_task += 1
            if progress_callback:
                progress_callback(current_task, total_tasks, "扫描大文件")
            self._scan_large_files(results, drives)
            # Notify category update in real-time
            if category_callback and results.get('large_files'):
                category_callback('large_files', results['large_files'])
        
        total_items = sum(len(items) for items in results.values())
        logger.info(f"扫描完成，找到 {total_items} 个可清理项目")
        return results
    
    def _scan_temp_files(self, results, drive='C'):
        """扫描临时文件"""
        temp_dirs = [
            os.environ.get('TEMP', f'{drive}:\\Windows\\Temp'),
            f'{drive}:\\Windows\\Temp',
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Temp')
        ]
        
        for temp_dir in temp_dirs:
            if self._cancel_flag:
                break
            if not temp_dir.upper().startswith(f'{drive.upper()}:'):
                continue
            if os.path.exists(temp_dir) and self._is_safe_path(temp_dir):
                self._scan_directory(results, 'temp', temp_dir)
    
    def _scan_recycle_bin(self, results, drive='C'):
        """扫描回收站"""
        recycle_bin = f'{drive}:\\$Recycle.Bin'
        if os.path.exists(recycle_bin):
            total_size = 0
            try:
                for root, _, files in os.walk(recycle_bin):
                    if self._cancel_flag:
                        break
                    self._check_pause()
                    for file in files:
                        try:
                            file_path = os.path.join(root, file)
                            if os.path.isfile(file_path):
                                total_size += os.path.getsize(file_path)
                        except (PermissionError, FileNotFoundError):
                            pass
                
                if total_size > 0:
                    results['recycle'].append({
                        'path': recycle_bin,
                        'size': total_size,
                        'type': 'recycle',
                        'drive': drive
                    })
            except (PermissionError, FileNotFoundError) as e:
                logger.warning(f"无法访问回收站: {e}")
    
    def _scan_browser_cache(self, results, drive='C'):
        """扫描浏览器缓存"""
        local_appdata = os.environ.get('LOCALAPPDATA', '')
        appdata = os.environ.get('APPDATA', '')
        
        cache_dirs = []
        
        # Chrome
        chrome_cache = os.path.join(local_appdata, 'Google', 'Chrome', 'User Data', 'Default', 'Cache')
        if chrome_cache.upper().startswith(f'{drive.upper()}:'):
            cache_dirs.append(chrome_cache)
        
        # Edge
        edge_cache = os.path.join(local_appdata, 'Microsoft', 'Edge', 'User Data', 'Default', 'Cache')
        if edge_cache.upper().startswith(f'{drive.upper()}:'):
            cache_dirs.append(edge_cache)
        
        # Firefox
        firefox_profiles = os.path.join(appdata, 'Mozilla', 'Firefox', 'Profiles')
        if firefox_profiles.upper().startswith(f'{drive.upper()}:') and os.path.exists(firefox_profiles):
            try:
                for profile in os.listdir(firefox_profiles):
                    profile_cache = os.path.join(firefox_profiles, profile, 'cache2')
                    if os.path.exists(profile_cache):
                        cache_dirs.append(profile_cache)
            except (PermissionError, FileNotFoundError):
                pass
        
        for cache_dir in cache_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(cache_dir) and self._is_safe_path(cache_dir):
                total_size = self._get_directory_size(cache_dir)
                if total_size > 0:
                    results['cache'].append({
                        'path': cache_dir,
                        'size': total_size,
                        'type': 'cache',
                        'drive': drive
                    })
    
    def _scan_system_logs(self, results, drive='C'):
        """扫描系统日志"""
        log_dirs = [
            f'{drive}:\\Windows\\Logs',
            f'{drive}:\\Windows\\debug'
        ]
        
        for log_dir in log_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(log_dir) and self._is_safe_path(log_dir):
                try:
                    for root, _, files in os.walk(log_dir):
                        if self._cancel_flag:
                            break
                        self._check_pause()
                        for file in files:
                            if file.endswith(('.log', '.etl', '.dmp')):
                                try:
                                    file_path = os.path.join(root, file)
                                    if os.path.isfile(file_path):
                                        file_size = os.path.getsize(file_path)
                                        results['logs'].append({
                                            'path': file_path,
                                            'size': file_size,
                                            'type': 'logs',
                                            'drive': drive
                                        })
                                except (PermissionError, FileNotFoundError):
                                    pass
                except (PermissionError, FileNotFoundError) as e:
                    logger.warning(f"无法访问日志目录 {log_dir}: {e}")
    
    def _scan_windows_updates(self, results, drive='C'):
        """扫描Windows更新缓存"""
        update_dirs = [
            f'{drive}:\\Windows\\SoftwareDistribution\\Download',
            f'{drive}:\\Windows\\SoftwareDistribution\\DataStore'
        ]
        
        for update_dir in update_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(update_dir) and self._is_safe_path(update_dir):
                total_size = self._get_directory_size(update_dir)
                if total_size > 0:
                    results['updates'].append({
                        'path': update_dir,
                        'size': total_size,
                        'type': 'updates',
                        'drive': drive
                    })
    
    def _scan_thumbnails_cache(self, results, drive='C'):
        """扫描缩略图缓存"""
        local_appdata = os.environ.get('LOCALAPPDATA', '')
        thumb_dir = os.path.join(local_appdata, 'Microsoft', 'Windows', 'Explorer')
        
        if not thumb_dir.upper().startswith(f'{drive.upper()}:'):
            return
        
        if os.path.exists(thumb_dir) and self._is_safe_path(thumb_dir):
            try:
                for thumb_file in glob.glob(os.path.join(thumb_dir, 'thumbcache_*.db')):
                    if self._cancel_flag:
                        break
                    self._check_pause()
                    try:
                        if os.path.isfile(thumb_file):
                            file_size = os.path.getsize(thumb_file)
                            results['thumbnails'].append({
                                'path': thumb_file,
                                'size': file_size,
                                'type': 'thumbnails',
                                'drive': drive
                            })
                    except (PermissionError, FileNotFoundError):
                        pass
            except (PermissionError, FileNotFoundError) as e:
                logger.warning(f"无法访问缩略图缓存: {e}")
    
    def _scan_prefetch(self, results, drive='C'):
        """扫描预读取文件"""
        prefetch_dir = f'{drive}:\\Windows\\Prefetch'
        
        if os.path.exists(prefetch_dir) and self._is_safe_path(prefetch_dir):
            try:
                for root, _, files in os.walk(prefetch_dir):
                    if self._cancel_flag:
                        break
                    self._check_pause()
                    for file in files:
                        if file.endswith('.pf'):
                            try:
                                file_path = os.path.join(root, file)
                                if os.path.isfile(file_path):
                                    file_size = os.path.getsize(file_path)
                                    results['prefetch'].append({
                                        'path': file_path,
                                        'size': file_size,
                                        'type': 'prefetch',
                                        'drive': drive
                                    })
                            except (PermissionError, FileNotFoundError):
                                pass
            except (PermissionError, FileNotFoundError) as e:
                logger.warning(f"无法访问预读取文件夹: {e}")
    
    def _scan_old_windows(self, results, drive='C'):
        """扫描旧Windows文件"""
        old_dirs = [
            f'{drive}:\\Windows.old',
            f'{drive}:\\$Windows.~BT',
            f'{drive}:\\$Windows.~WS'
        ]
        
        for old_dir in old_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(old_dir) and self._is_safe_path(old_dir):
                total_size = self._get_directory_size(old_dir)
                if total_size > 0:
                    results['old_windows'].append({
                        'path': old_dir,
                        'size': total_size,
                        'type': 'old_windows',
                        'drive': drive
                    })
    
    def _scan_error_reports(self, results, drive='C'):
        """扫描错误报告"""
        error_dirs = [
            f'{drive}:\\ProgramData\\Microsoft\\Windows\\WER',
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'WER')
        ]
        
        for error_dir in error_dirs:
            if self._cancel_flag:
                break
            if not error_dir.upper().startswith(f'{drive.upper()}:'):
                continue
            if os.path.exists(error_dir) and self._is_safe_path(error_dir):
                total_size = self._get_directory_size(error_dir)
                if total_size > 0:
                    results['error_reports'].append({
                        'path': error_dir,
                        'size': total_size,
                        'type': 'error_reports',
                        'drive': drive
                    })
    
    def _scan_memory_dumps(self, results, drive='C'):
        """扫描内存转储文件"""
        dump_paths = [
            f'{drive}:\\Windows\\Minidump',
            f'{drive}:\\Windows\\MEMORY.DMP',
            f'{drive}:\\Windows\\memory.dmp'
        ]
        
        for dump_path in dump_paths:
            if self._cancel_flag:
                break
            if os.path.exists(dump_path) and self._is_safe_path(dump_path):
                try:
                    if os.path.isfile(dump_path):
                        file_size = os.path.getsize(dump_path)
                        if file_size > 0:
                            results['memory_dumps'].append({
                                'path': dump_path,
                                'size': file_size,
                                'type': 'memory_dumps',
                                'drive': drive
                            })
                    else:
                        total_size = self._get_directory_size(dump_path)
                        if total_size > 0:
                            results['memory_dumps'].append({
                                'path': dump_path,
                                'size': total_size,
                                'type': 'memory_dumps',
                                'drive': drive
                            })
                except (PermissionError, FileNotFoundError):
                    pass
    
    def _scan_app_cache(self, results, drive='C'):
        """扫描应用程序缓存"""
        local_appdata = os.environ.get('LOCALAPPDATA', '')
        appdata = os.environ.get('APPDATA', '')
        
        cache_dirs = [
            os.path.join(local_appdata, 'Microsoft', 'Teams', 'Cache'),
            os.path.join(appdata, 'Slack', 'Cache'),
            os.path.join(appdata, 'discord', 'Cache'),
            os.path.join(local_appdata, 'Microsoft', 'Windows', 'INetCache', 'IE')
        ]
        
        for cache_dir in cache_dirs:
            if self._cancel_flag:
                break
            if not cache_dir.upper().startswith(f'{drive.upper()}:'):
                continue
            if os.path.exists(cache_dir) and self._is_safe_path(cache_dir):
                total_size = self._get_directory_size(cache_dir)
                if total_size > 0:
                    results['app_cache'].append({
                        'path': cache_dir,
                        'size': total_size,
                        'type': 'app_cache',
                        'drive': drive
                    })
    
    def _scan_installer_cache(self, results, drive='C'):
        """扫描安装程序缓存"""
        installer_dirs = [
            f'{drive}:\\Windows\\Installer',
            f'{drive}:\\ProgramData\\Package Cache'
        ]
        
        old_threshold = datetime.datetime.now() - datetime.timedelta(days=30)
        
        for installer_dir in installer_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(installer_dir) and self._is_safe_path(installer_dir):
                try:
                    for root, _, files in os.walk(installer_dir):
                        if self._cancel_flag:
                            break
                        self._check_pause()
                        for file in files:
                            if file.lower().endswith(('.tmp', '.temp', '.log', '.old')):
                                try:
                                    file_path = os.path.join(root, file)
                                    if os.path.isfile(file_path):
                                        mod_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
                                        if mod_time < old_threshold:
                                            file_size = os.path.getsize(file_path)
                                            results['installer_cache'].append({
                                                'path': file_path,
                                                'size': file_size,
                                                'type': 'installer_cache',
                                                'drive': drive
                                            })
                                except (PermissionError, FileNotFoundError):
                                    pass
                except (PermissionError, FileNotFoundError) as e:
                    logger.warning(f"无法访问安装程序缓存: {e}")
    
    def _scan_delivery_optimization(self, results, drive='C'):
        """扫描Windows传递优化缓存"""
        delivery_dirs = [
            f'{drive}:\\Windows\\ServiceProfiles\\NetworkService\\AppData\\Local\\Microsoft\\Windows\\DeliveryOptimization\\Cache',
            f'{drive}:\\Windows\\SoftwareDistribution\\DeliveryOptimization\\Cache'
        ]
        
        for delivery_dir in delivery_dirs:
            if self._cancel_flag:
                break
            if os.path.exists(delivery_dir) and self._is_safe_path(delivery_dir):
                total_size = self._get_directory_size(delivery_dir)
                if total_size > 0:
                    results['delivery_opt'].append({
                        'path': delivery_dir,
                        'size': total_size,
                        'type': 'delivery_opt',
                        'drive': drive
                    })
    
    def _scan_empty_folders(self, results, drives):
        """扫描空文件夹"""
        for drive in drives:
            if self._cancel_flag:
                break
            
            # 只扫描用户目录下的空文件夹
            user_dirs = [
                f'{drive}:\\Users'
            ]
            
            for base_dir in user_dirs:
                if not os.path.exists(base_dir):
                    continue
                
                try:
                    for root, dirs, files in os.walk(base_dir, topdown=False):
                        if self._cancel_flag:
                            break
                        self._check_pause()
                        
                        # 跳过系统目录
                        if not self._is_safe_path(root):
                            continue
                        
                        # 检查是否为空目录
                        if not dirs and not files:
                            try:
                                # 确认目录确实为空
                                if not os.listdir(root):
                                    results['empty_folders'].append({
                                        'path': root,
                                        'size': 0,
                                        'type': 'empty_folders',
                                        'drive': drive
                                    })
                            except (PermissionError, FileNotFoundError):
                                pass
                except (PermissionError, FileNotFoundError) as e:
                    logger.warning(f"扫描空文件夹时出错: {e}")
    
    def _scan_large_files(self, results, drives):
        """扫描大文件"""
        exclude_dirs = ['Windows', 'Program Files', 'Program Files (x86)', '$Recycle.Bin']
        exclude_extensions = ['.sys', '.dll', '.exe', '.msi', '.mui']
        
        for drive in drives:
            if self._cancel_flag:
                break
            
            scan_dirs = [f'{drive}:\\Users']
            
            for scan_dir in scan_dirs:
                if not os.path.exists(scan_dir):
                    continue
                
                try:
                    for root, dirs, files in os.walk(scan_dir):
                        if self._cancel_flag:
                            break
                        self._check_pause()
                        
                        # 跳过排除目录
                        dirs[:] = [d for d in dirs if d not in exclude_dirs]
                        
                        for file in files:
                            try:
                                # 跳过排除的文件类型
                                if any(file.lower().endswith(ext) for ext in exclude_extensions):
                                    continue
                                
                                file_path = os.path.join(root, file)
                                if os.path.isfile(file_path) and self._is_safe_path(file_path):
                                    file_size = os.path.getsize(file_path)
                                    if file_size >= self.large_file_threshold:
                                        mod_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
                                        _, ext = os.path.splitext(file_path)
                                        
                                        results['large_files'].append({
                                            'path': file_path,
                                            'size': file_size,
                                            'type': 'large_files',
                                            'drive': drive,
                                            'modified': mod_time.strftime('%Y-%m-%d %H:%M:%S'),
                                            'extension': ext.lower() if ext else ''
                                        })
                            except (PermissionError, FileNotFoundError):
                                pass
                except (PermissionError, FileNotFoundError) as e:
                    logger.warning(f"扫描大文件时出错: {e}")
        
        # 按大小排序，只保留前100个
        results['large_files'].sort(key=lambda x: x['size'], reverse=True)
        results['large_files'] = results['large_files'][:100]
    
    def _scan_full_disk_by_type(self, results, drives, junk_type):
        """
        Full disk scan for specific junk file types.
        
        Args:
            results: Results dictionary to store found items
            drives: List of drive letters to scan
            junk_type: Type of junk files to scan (junk_tmp, junk_cache, etc.)
        """
        extensions = FULL_DISK_SCAN_EXTENSIONS.get(junk_type, [])
        if not extensions:
            return
        
        # Build exclude directory set for fast lookup
        exclude_dirs_lower = set(d.lower() for d in FULL_DISK_SCAN_EXCLUDE_DIRS)
        
        for drive in drives:
            if self._cancel_flag:
                break
            
            drive_root = f'{drive}:\\'
            
            try:
                for root, dirs, files in os.walk(drive_root):
                    if self._cancel_flag:
                        break
                    
                    self._check_pause()
                    
                    # Skip excluded directories
                    rel_path = root[len(drive_root):].lower() if root.startswith(drive_root) else root.lower()
                    
                    # Check if current path should be excluded
                    should_skip = False
                    for exclude_dir in exclude_dirs_lower:
                        if rel_path.startswith(exclude_dir) or rel_path == exclude_dir:
                            should_skip = True
                            break
                    
                    if should_skip:
                        dirs[:] = []  # Don't recurse into excluded directories
                        continue
                    
                    # Filter out excluded directories from traversal
                    dirs[:] = [d for d in dirs if not any(
                        d.lower() == excl.lower() or d.lower().startswith(excl.lower() + '\\')
                        for excl in FULL_DISK_SCAN_EXCLUDE_DIRS
                    )]
                    
                    # Scan files
                    for file in files:
                        if self._cancel_flag:
                            break
                        
                        # Check file extension
                        file_lower = file.lower()
                        if not any(file_lower.endswith(ext) for ext in extensions):
                            continue
                        
                        try:
                            file_path = os.path.join(root, file)
                            
                            # Skip if not a safe path
                            if not self._is_safe_path(file_path):
                                continue
                            
                            if os.path.isfile(file_path):
                                file_size = os.path.getsize(file_path)
                                
                                # Only include files larger than 0 bytes
                                if file_size > 0:
                                    results[junk_type].append({
                                        'path': file_path,
                                        'size': file_size,
                                        'type': junk_type,
                                        'drive': drive
                                    })
                        except (PermissionError, FileNotFoundError, OSError):
                            pass
            
            except (PermissionError, FileNotFoundError, OSError) as e:
                logger.warning(f"Full disk scan error on {drive}: {e}")
        
        # Sort by size descending
        results[junk_type].sort(key=lambda x: x['size'], reverse=True)
        
        # Limit to prevent too many results
        max_results = 500
        if len(results[junk_type]) > max_results:
            results[junk_type] = results[junk_type][:max_results]
            logger.info(f"Full disk scan {junk_type}: limited to {max_results} results")
    
    # ==================== 辅助方法 ====================
    
    def _scan_directory(self, results, category, directory):
        """扫描目录中的文件"""
        try:
            for root, _, files in os.walk(directory):
                if self._cancel_flag:
                    break
                self._check_pause()
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        if os.path.isfile(file_path):
                            file_size = os.path.getsize(file_path)
                            results[category].append({
                                'path': file_path,
                                'size': file_size,
                                'type': category
                            })
                    except (PermissionError, FileNotFoundError):
                        pass
        except (PermissionError, FileNotFoundError) as e:
            logger.warning(f"无法扫描目录 {directory}: {e}")
    
    def _get_directory_size(self, directory):
        """获取目录总大小"""
        total_size = 0
        try:
            for root, _, files in os.walk(directory):
                if self._cancel_flag:
                    break
                self._check_pause()
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        if os.path.isfile(file_path):
                            total_size += os.path.getsize(file_path)
                    except (PermissionError, FileNotFoundError):
                        pass
        except (PermissionError, FileNotFoundError):
            pass
        return total_size
    
    def _is_safe_path(self, path):
        """检查路径是否安全"""
        path_upper = path.upper()
        
        for safe_pattern in self.safe_paths:
            # 处理通配符模式
            if '*' in safe_pattern:
                import fnmatch
                pattern_upper = safe_pattern.upper()
                if fnmatch.fnmatch(path_upper, f'*\\{pattern_upper}') or \
                   fnmatch.fnmatch(path_upper, f'*\\{pattern_upper}\\*'):
                    return False
            else:
                # 精确匹配
                if f'\\{safe_pattern.upper()}' in path_upper or \
                   path_upper.endswith(f'\\{safe_pattern.upper()}'):
                    return False
        
        return True
    
    # ==================== 清理方法 ====================
    
    def clean_selected(self, items, progress_callback=None):
        """清理选中的项目"""
        self.reset_flags()
        logger.info(f"开始清理 {len(items)} 个项目")
        
        results = {
            'cleaned_items': [],
            'errors': [],
            'freed_space': 0
        }
        
        # 创建备份目录
        current_backup_dir = None
        if self.options.get('backup'):
            current_backup_dir = os.path.join(
                self.backup_dir,
                datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            )
            os.makedirs(current_backup_dir, exist_ok=True)
            self._clean_old_backups()
        
        total = len(items)
        for i, item in enumerate(items):
            if self._cancel_flag:
                break
            
            self._check_pause()
            
            if progress_callback:
                progress_callback(i + 1, total, f"正在清理: {os.path.basename(item['path'])}")
            
            try:
                path = item['path']
                item_type = item.get('type', 'unknown')
                
                if not self._is_safe_path(path):
                    logger.warning(f"跳过不安全路径: {path}")
                    results['errors'].append({'path': path, 'error': '不安全的路径'})
                    continue
                
                if item_type == 'recycle':
                    if not self.options.get('simulate'):
                        self._empty_recycle_bin()
                    results['freed_space'] += item['size']
                    results['cleaned_items'].append(path)
                elif item_type == 'empty_folders':
                    freed = self._clean_empty_folder(path)
                    results['freed_space'] += freed
                    results['cleaned_items'].append(path)
                elif os.path.isdir(path):
                    freed = self._clean_directory(path, current_backup_dir)
                    results['freed_space'] += freed
                    results['cleaned_items'].append(path)
                elif os.path.isfile(path):
                    freed = self._clean_file(path, current_backup_dir)
                    results['freed_space'] += freed
                    results['cleaned_items'].append(path)
                
                if self.options.get('simulate'):
                    results['freed_space'] = sum(item['size'] for item in items[:i+1])
                    
            except Exception as e:
                logger.error(f"清理项目 {item['path']} 时出错: {e}")
                results['errors'].append({'path': item['path'], 'error': str(e)})
        
        logger.info(f"清理完成，释放空间: {results['freed_space']} 字节")
        return results
    
    def _clean_file(self, file_path, backup_dir=None):
        """清理单个文件"""
        try:
            if not os.path.exists(file_path):
                return 0
            
            file_size = os.path.getsize(file_path)
            
            if self.options.get('simulate'):
                logger.info(f"模拟删除文件: {file_path}")
                return file_size
            
            # 备份
            if backup_dir:
                try:
                    rel_path = os.path.basename(file_path)
                    backup_path = os.path.join(backup_dir, rel_path)
                    shutil.copy2(file_path, backup_path)
                except Exception as e:
                    logger.warning(f"备份文件失败: {e}")
            
            # 删除
            os.remove(file_path)
            logger.info(f"已删除文件: {file_path}")
            return file_size
            
        except Exception as e:
            logger.error(f"清理文件失败 {file_path}: {e}")
            raise
    
    def _clean_directory(self, dir_path, backup_dir=None):
        """清理目录"""
        try:
            if not os.path.exists(dir_path):
                return 0
            
            total_freed = 0
            
            if self.options.get('simulate'):
                logger.info(f"模拟清理目录: {dir_path}")
                return self._get_directory_size(dir_path)
            
            for root, dirs, files in os.walk(dir_path, topdown=False):
                if self._cancel_flag:
                    break
                self._check_pause()
                
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        
                        if backup_dir:
                            try:
                                rel_path = os.path.relpath(file_path, dir_path)
                                backup_path = os.path.join(backup_dir, rel_path)
                                os.makedirs(os.path.dirname(backup_path), exist_ok=True)
                                shutil.copy2(file_path, backup_path)
                            except Exception:
                                pass
                        
                        if os.path.isfile(file_path):
                            file_size = os.path.getsize(file_path)
                            os.remove(file_path)
                            total_freed += file_size
                    except (PermissionError, FileNotFoundError):
                        pass
                
                for dir_name in dirs:
                    try:
                        dir_to_remove = os.path.join(root, dir_name)
                        if os.path.exists(dir_to_remove) and not os.listdir(dir_to_remove):
                            os.rmdir(dir_to_remove)
                    except (PermissionError, FileNotFoundError):
                        pass
            
            return total_freed
        except Exception as e:
            logger.error(f"清理目录失败 {dir_path}: {e}")
            raise
    
    def _clean_empty_folder(self, folder_path):
        """清理空文件夹"""
        try:
            if not os.path.exists(folder_path):
                return 0
            
            if self.options.get('simulate'):
                logger.info(f"模拟删除空文件夹: {folder_path}")
                return 0
            
            if not os.listdir(folder_path):
                os.rmdir(folder_path)
                logger.info(f"已删除空文件夹: {folder_path}")
            return 0
        except Exception as e:
            logger.error(f"删除空文件夹失败 {folder_path}: {e}")
            raise
    
    def _empty_recycle_bin(self):
        """清空回收站"""
        try:
            import subprocess
            subprocess.run(
                ['powershell.exe', '-Command', 'Clear-RecycleBin', '-Force', '-ErrorAction', 'SilentlyContinue'],
                check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            logger.info("已清空回收站")
            return True
        except Exception as e:
            logger.error(f"清空回收站失败: {e}")
            return False
    
    def _clean_old_backups(self):
        """清理旧备份"""
        try:
            if not os.path.exists(self.backup_dir):
                return
            
            backups = []
            for item in os.listdir(self.backup_dir):
                item_path = os.path.join(self.backup_dir, item)
                if os.path.isdir(item_path):
                    try:
                        backup_time = datetime.datetime.strptime(item, '%Y%m%d_%H%M%S')
                        backups.append((item_path, backup_time))
                    except ValueError:
                        pass
            
            # 按时间排序
            backups.sort(key=lambda x: x[1], reverse=True)
            
            # 删除超出数量限制的备份
            for backup_path, _ in backups[self.max_backups:]:
                try:
                    shutil.rmtree(backup_path)
                    logger.info(f"删除旧备份: {backup_path}")
                except Exception as e:
                    logger.error(f"删除旧备份失败: {e}")
        except Exception as e:
            logger.error(f"清理旧备份失败: {e}")
    
    @staticmethod
    def format_size(size_bytes):
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 ** 2:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 ** 3:
            return f"{size_bytes / (1024 ** 2):.2f} MB"
        else:
            return f"{size_bytes / (1024 ** 3):.2f} GB"

