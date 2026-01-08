#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
LightSpeedCleaner - Advanced Cleaning Module
Provides system restore point cleanup, memory optimization, custom paths,
and system tools integration.
"""

import os
import subprocess
import ctypes
import json
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger('LightSpeedCleaner.AdvancedCleaner')

# Default settings file path
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), 'settings.json')

# Default settings template
DEFAULT_SETTINGS = {
    "custom_clean_paths": [],
    "large_file_threshold_mb": 100,
    "scan_depth": 10,
    "exclude_extensions": [".sys", ".dll", ".exe"],
    "spacesniffer_path": ""
}


class AdvancedCleaner:
    """Advanced cleaning operations handler"""
    
    def __init__(self):
        """Initialize advanced cleaner"""
        self.settings = self._load_settings()
    
    # ==================== Settings Management ====================
    
    def _load_settings(self) -> Dict[str, Any]:
        """Load settings from settings.json"""
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    # Merge with defaults for any missing keys
                    for key, value in DEFAULT_SETTINGS.items():
                        if key not in settings:
                            settings[key] = value
                    logger.info(f"Settings loaded from {SETTINGS_FILE}")
                    return settings
            except Exception as e:
                logger.warning(f"Failed to load settings: {e}, using defaults")
        
        # Create default settings file
        self._save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()
    
    def _save_settings(self, settings: Dict[str, Any]) -> bool:
        """Save settings to settings.json"""
        try:
            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
            logger.info(f"Settings saved to {SETTINGS_FILE}")
            return True
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")
            return False
    
    def get_settings(self) -> Dict[str, Any]:
        """Get current settings"""
        return self.settings.copy()
    
    def update_settings(self, new_settings: Dict[str, Any]) -> bool:
        """Update and save settings"""
        self.settings.update(new_settings)
        return self._save_settings(self.settings)
    
    # ==================== Custom Clean Paths ====================
    
    def get_custom_paths(self) -> List[str]:
        """Get list of custom clean paths"""
        return self.settings.get('custom_clean_paths', [])
    
    def add_custom_path(self, path: str) -> bool:
        """Add a custom clean path"""
        if not os.path.exists(path):
            logger.warning(f"Path does not exist: {path}")
            return False
        
        paths = self.settings.get('custom_clean_paths', [])
        if path not in paths:
            paths.append(path)
            self.settings['custom_clean_paths'] = paths
            return self._save_settings(self.settings)
        return True
    
    def remove_custom_path(self, path: str) -> bool:
        """Remove a custom clean path"""
        paths = self.settings.get('custom_clean_paths', [])
        if path in paths:
            paths.remove(path)
            self.settings['custom_clean_paths'] = paths
            return self._save_settings(self.settings)
        return True
    
    def scan_custom_paths(self, progress_callback=None) -> List[Dict[str, Any]]:
        """Scan custom paths for cleanable files"""
        results = []
        paths = self.get_custom_paths()
        
        for i, path in enumerate(paths):
            if progress_callback:
                progress_callback(i + 1, len(paths), f"Scanning: {path}")
            
            if not os.path.exists(path):
                continue
            
            try:
                if os.path.isfile(path):
                    size = os.path.getsize(path)
                    results.append({
                        'path': path,
                        'size': size,
                        'type': 'custom_path'
                    })
                elif os.path.isdir(path):
                    total_size = 0
                    for root, _, files in os.walk(path):
                        for file in files:
                            try:
                                file_path = os.path.join(root, file)
                                total_size += os.path.getsize(file_path)
                            except (PermissionError, FileNotFoundError):
                                pass
                    
                    if total_size > 0:
                        results.append({
                            'path': path,
                            'size': total_size,
                            'type': 'custom_path'
                        })
            except Exception as e:
                logger.warning(f"Error scanning {path}: {e}")
        
        return results
    
    # ==================== System Restore Points ====================
    
    @staticmethod
    def is_admin() -> bool:
        """Check if running with administrator privileges"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False
    
    def delete_restore_points(self, progress_callback=None) -> Dict[str, Any]:
        """
        Delete all system restore points using vssadmin.
        Requires administrator privileges.
        
        Returns:
            dict: Result with 'success', 'message', and 'error' keys
        """
        result = {
            'success': False,
            'message': '',
            'error': None
        }
        
        if not self.is_admin():
            result['error'] = 'Administrator privileges required'
            result['message'] = '需要管理员权限才能删除系统还原点'
            logger.warning("Cannot delete restore points: not running as admin")
            return result
        
        if progress_callback:
            progress_callback(0, 100, "正在删除系统还原点...")
        
        try:
            # Use vssadmin to delete all shadow copies
            cmd = ['vssadmin', 'Delete', 'Shadows', '/All', '/Quiet']
            
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True,
                timeout=300  # 5 minutes timeout
            )
            
            if progress_callback:
                progress_callback(100, 100, "完成")
            
            if process.returncode == 0:
                result['success'] = True
                result['message'] = '系统还原点已成功删除'
                logger.info("System restore points deleted successfully")
            else:
                result['error'] = process.stderr or 'Unknown error'
                result['message'] = f'删除失败: {process.stderr}'
                logger.error(f"Failed to delete restore points: {process.stderr}")
        
        except subprocess.TimeoutExpired:
            result['error'] = 'Operation timed out'
            result['message'] = '操作超时，请手动删除还原点'
            logger.error("Delete restore points operation timed out")
        
        except Exception as e:
            result['error'] = str(e)
            result['message'] = f'删除失败: {str(e)}'
            logger.error(f"Error deleting restore points: {e}")
        
        return result
    
    def get_restore_points_info(self) -> Dict[str, Any]:
        """
        Get information about system restore points.
        
        Returns:
            dict: Information about restore points
        """
        result = {
            'count': 0,
            'total_size': 'Unknown',
            'points': [],
            'error': None
        }
        
        try:
            # Use vssadmin to list shadow copies
            cmd = ['vssadmin', 'List', 'Shadows']
            
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True,
                timeout=60
            )
            
            if process.returncode == 0:
                output = process.stdout
                # Count shadow copies
                result['count'] = output.count('Shadow Copy Volume:')
                logger.info(f"Found {result['count']} restore points")
            else:
                result['error'] = process.stderr
        
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"Error getting restore points info: {e}")
        
        return result
    
    # ==================== Memory Optimization ====================
    
    def optimize_memory(self, progress_callback=None) -> Dict[str, Any]:
        """
        Optimize system memory by clearing working sets.
        Uses Windows API to free unused memory.
        
        Returns:
            dict: Result with memory stats before and after
        """
        result = {
            'success': False,
            'before_mb': 0,
            'after_mb': 0,
            'freed_mb': 0,
            'message': '',
            'error': None
        }
        
        if progress_callback:
            progress_callback(0, 100, "正在优化内存...")
        
        try:
            # Get memory info before optimization
            before_info = self._get_memory_info()
            result['before_mb'] = before_info.get('available_mb', 0)
            
            if progress_callback:
                progress_callback(30, 100, "清理进程工作集...")
            
            # Method 1: Empty working sets of all processes
            self._empty_working_sets()
            
            if progress_callback:
                progress_callback(60, 100, "清理系统缓存...")
            
            # Method 2: Call SetProcessWorkingSetSize on current process
            self._trim_current_process()
            
            if progress_callback:
                progress_callback(90, 100, "完成内存优化...")
            
            # Get memory info after optimization
            after_info = self._get_memory_info()
            result['after_mb'] = after_info.get('available_mb', 0)
            result['freed_mb'] = result['after_mb'] - result['before_mb']
            
            if progress_callback:
                progress_callback(100, 100, "完成")
            
            result['success'] = True
            if result['freed_mb'] > 0:
                result['message'] = f'内存优化成功，释放了 {result["freed_mb"]:.1f} MB'
            else:
                result['message'] = '内存优化完成，系统内存已处于较优状态'
            
            logger.info(f"Memory optimization: freed {result['freed_mb']:.1f} MB")
        
        except Exception as e:
            result['error'] = str(e)
            result['message'] = f'内存优化失败: {str(e)}'
            logger.error(f"Memory optimization failed: {e}")
        
        return result
    
    def _get_memory_info(self) -> Dict[str, float]:
        """Get current memory information"""
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            
            return {
                'total_mb': stat.ullTotalPhys / (1024 * 1024),
                'available_mb': stat.ullAvailPhys / (1024 * 1024),
                'used_mb': (stat.ullTotalPhys - stat.ullAvailPhys) / (1024 * 1024),
                'percent': stat.dwMemoryLoad
            }
        except Exception as e:
            logger.error(f"Failed to get memory info: {e}")
            return {'total_mb': 0, 'available_mb': 0, 'used_mb': 0, 'percent': 0}
    
    def _empty_working_sets(self):
        """Empty working sets of processes to free memory"""
        try:
            # Try to use EmptyWorkingSet API
            psapi = ctypes.windll.psapi
            kernel32 = ctypes.windll.kernel32
            
            # Get list of process IDs
            process_ids = (ctypes.c_ulong * 1024)()
            bytes_returned = ctypes.c_ulong()
            
            if psapi.EnumProcesses(
                ctypes.byref(process_ids),
                ctypes.sizeof(process_ids),
                ctypes.byref(bytes_returned)
            ):
                num_processes = bytes_returned.value // ctypes.sizeof(ctypes.c_ulong)
                
                for i in range(num_processes):
                    pid = process_ids[i]
                    if pid == 0:
                        continue
                    
                    try:
                        # Open process with required access
                        PROCESS_QUERY_INFORMATION = 0x0400
                        PROCESS_SET_QUOTA = 0x0100
                        
                        handle = kernel32.OpenProcess(
                            PROCESS_QUERY_INFORMATION | PROCESS_SET_QUOTA,
                            False,
                            pid
                        )
                        
                        if handle:
                            # Empty working set
                            psapi.EmptyWorkingSet(handle)
                            kernel32.CloseHandle(handle)
                    except Exception:
                        pass
        
        except Exception as e:
            logger.warning(f"Empty working sets failed: {e}")
    
    def _trim_current_process(self):
        """Trim working set of current process"""
        try:
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetCurrentProcess()
            kernel32.SetProcessWorkingSetSize(handle, -1, -1)
        except Exception as e:
            logger.warning(f"Trim current process failed: {e}")
    
    # ==================== System Tools Integration ====================
    
    def open_disk_cleanup(self, drive: str = 'C') -> Dict[str, Any]:
        """
        Open Windows Disk Cleanup tool (cleanmgr).
        
        Args:
            drive: Drive letter to clean (default: C)
            
        Returns:
            dict: Result with success status
        """
        result = {
            'success': False,
            'message': '',
            'error': None
        }
        
        try:
            # Launch cleanmgr for specified drive
            cmd = f'cleanmgr /d {drive}'
            subprocess.Popen(cmd, shell=True)
            
            result['success'] = True
            result['message'] = f'已打开 {drive}: 盘的磁盘清理工具'
            logger.info(f"Opened disk cleanup for drive {drive}")
        
        except Exception as e:
            result['error'] = str(e)
            result['message'] = f'无法打开磁盘清理工具: {str(e)}'
            logger.error(f"Failed to open disk cleanup: {e}")
        
        return result
    
    def open_storage_settings(self) -> Dict[str, Any]:
        """
        Open Windows Storage Settings (Storage Sense).
        
        Returns:
            dict: Result with success status
        """
        result = {
            'success': False,
            'message': '',
            'error': None
        }
        
        try:
            # Open storage settings using ms-settings protocol
            os.startfile('ms-settings:storagesense')
            
            result['success'] = True
            result['message'] = '已打开Windows存储设置'
            logger.info("Opened Windows storage settings")
        
        except Exception as e:
            result['error'] = str(e)
            result['message'] = f'无法打开存储设置: {str(e)}'
            logger.error(f"Failed to open storage settings: {e}")
        
        return result
    
    def open_disk_analyzer(self) -> Dict[str, Any]:
        """
        Open disk space analyzer (SpaceSniffer or fallback to Explorer).
        
        Returns:
            dict: Result with success status and tool used
        """
        result = {
            'success': False,
            'message': '',
            'tool': None,
            'error': None
        }
        
        # Check for SpaceSniffer in settings
        spacesniffer_path = self.settings.get('spacesniffer_path', '')
        
        # Common SpaceSniffer locations
        possible_paths = [
            spacesniffer_path,
            os.path.join(os.path.dirname(__file__), 'tools', 'SpaceSniffer.exe'),
            os.path.join(os.path.dirname(__file__), 'SpaceSniffer.exe'),
            r'C:\Program Files\SpaceSniffer\SpaceSniffer.exe',
            r'C:\Program Files (x86)\SpaceSniffer\SpaceSniffer.exe',
        ]
        
        # Try to find and launch SpaceSniffer
        for path in possible_paths:
            if path and os.path.exists(path):
                try:
                    subprocess.Popen([path])
                    result['success'] = True
                    result['tool'] = 'SpaceSniffer'
                    result['message'] = '已打开SpaceSniffer磁盘分析工具'
                    logger.info(f"Opened SpaceSniffer from {path}")
                    return result
                except Exception as e:
                    logger.warning(f"Failed to open SpaceSniffer at {path}: {e}")
        
        # Fallback: Try WizTree (another popular analyzer)
        wiztree_paths = [
            r'C:\Program Files\WizTree\WizTree64.exe',
            r'C:\Program Files (x86)\WizTree\WizTree.exe',
        ]
        
        for path in wiztree_paths:
            if os.path.exists(path):
                try:
                    subprocess.Popen([path])
                    result['success'] = True
                    result['tool'] = 'WizTree'
                    result['message'] = '已打开WizTree磁盘分析工具'
                    logger.info(f"Opened WizTree from {path}")
                    return result
                except Exception as e:
                    logger.warning(f"Failed to open WizTree at {path}: {e}")
        
        # Final fallback: Open Explorer with disk view
        try:
            # Open "This PC" view
            subprocess.Popen(['explorer.exe', '::{20D04FE0-3AEA-1069-A2D8-08002B30309D}'])
            result['success'] = True
            result['tool'] = 'Explorer'
            result['message'] = '已打开资源管理器（未找到SpaceSniffer，建议下载安装）'
            logger.info("Opened Explorer as fallback disk analyzer")
        
        except Exception as e:
            result['error'] = str(e)
            result['message'] = f'无法打开磁盘分析工具: {str(e)}'
            logger.error(f"Failed to open any disk analyzer: {e}")
        
        return result
    
    def set_spacesniffer_path(self, path: str) -> bool:
        """Set custom SpaceSniffer executable path"""
        if os.path.exists(path) and path.lower().endswith('.exe'):
            self.settings['spacesniffer_path'] = path
            return self._save_settings(self.settings)
        return False
    
    # ==================== Utility Methods ====================
    
    @staticmethod
    def run_as_admin(cmd: str) -> bool:
        """
        Request to run a command as administrator.
        
        Args:
            cmd: Command to execute
            
        Returns:
            bool: True if UAC elevation was requested
        """
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", "cmd.exe", f"/c {cmd}", None, 1
            )
            return True
        except Exception as e:
            logger.error(f"Failed to request admin elevation: {e}")
            return False

