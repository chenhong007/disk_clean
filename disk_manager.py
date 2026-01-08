#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 盘符管理模块
"""

import os
import string
import ctypes
import logging
from config import EXCLUDED_DRIVE_TYPES

logger = logging.getLogger('LightSpeedCleaner.DiskManager')


class DiskManager:
    """盘符管理器"""
    
    # 驱动器类型常量
    DRIVE_UNKNOWN = 0
    DRIVE_NO_ROOT_DIR = 1
    DRIVE_REMOVABLE = 2
    DRIVE_FIXED = 3
    DRIVE_REMOTE = 4
    DRIVE_CDROM = 5
    DRIVE_RAMDISK = 6
    
    # 驱动器类型名称映射
    DRIVE_TYPE_NAMES = {
        0: "未知",
        1: "无效",
        2: "可移动磁盘",
        3: "本地磁盘",
        4: "网络驱动器",
        5: "光驱",
        6: "RAM磁盘"
    }
    
    def __init__(self):
        """初始化盘符管理器"""
        self._drives_cache = None
    
    def get_all_drives(self, refresh=False):
        """
        获取所有可用盘符
        
        Args:
            refresh: 是否刷新缓存
            
        Returns:
            list: 盘符信息列表
        """
        if self._drives_cache is not None and not refresh:
            return self._drives_cache
        
        drives = []
        
        try:
            # 使用Windows API获取逻辑驱动器
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    drive_path = f"{letter}:\\"
                    drive_type = ctypes.windll.kernel32.GetDriveTypeW(drive_path)
                    
                    # 过滤不需要的驱动器类型
                    if drive_type not in EXCLUDED_DRIVE_TYPES:
                        drive_info = self._get_drive_info(letter, drive_type)
                        if drive_info:
                            drives.append(drive_info)
                
                bitmask >>= 1
        
        except Exception as e:
            logger.error(f"获取驱动器列表失败: {e}")
        
        self._drives_cache = drives
        return drives
    
    def _get_drive_info(self, letter, drive_type):
        """
        获取单个盘符的详细信息
        
        Args:
            letter: 盘符字母
            drive_type: 驱动器类型
            
        Returns:
            dict: 盘符信息字典
        """
        drive_path = f"{letter}:\\"
        
        try:
            # 检查驱动器是否可访问
            if not os.path.exists(drive_path):
                return None
            
            # 获取磁盘空间信息
            free_bytes = ctypes.c_ulonglong(0)
            total_bytes = ctypes.c_ulonglong(0)
            
            result = ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                ctypes.c_wchar_p(drive_path),
                None,
                ctypes.pointer(total_bytes),
                ctypes.pointer(free_bytes)
            )
            
            if result == 0:
                return None
            
            total_gb = total_bytes.value / (1024 ** 3)
            free_gb = free_bytes.value / (1024 ** 3)
            used_gb = total_gb - free_gb
            percent = (used_gb / total_gb * 100) if total_gb > 0 else 0
            
            # 获取卷标
            volume_name = self._get_volume_label(drive_path)
            
            return {
                'letter': letter,
                'path': drive_path,
                'type': drive_type,
                'type_name': self.DRIVE_TYPE_NAMES.get(drive_type, "未知"),
                'volume_name': volume_name,
                'total_bytes': total_bytes.value,
                'free_bytes': free_bytes.value,
                'used_bytes': total_bytes.value - free_bytes.value,
                'total_gb': round(total_gb, 2),
                'free_gb': round(free_gb, 2),
                'used_gb': round(used_gb, 2),
                'percent': round(percent, 1),
                'is_system': letter.upper() == 'C'
            }
        
        except Exception as e:
            logger.warning(f"获取盘符 {letter}: 信息失败: {e}")
            return None
    
    def _get_volume_label(self, drive_path):
        """
        获取卷标
        
        Args:
            drive_path: 驱动器路径
            
        Returns:
            str: 卷标名称
        """
        try:
            volume_name_buffer = ctypes.create_unicode_buffer(1024)
            file_system_name_buffer = ctypes.create_unicode_buffer(1024)
            serial_number = ctypes.c_ulong()
            max_component_length = ctypes.c_ulong()
            file_system_flags = ctypes.c_ulong()
            
            result = ctypes.windll.kernel32.GetVolumeInformationW(
                ctypes.c_wchar_p(drive_path),
                volume_name_buffer,
                ctypes.sizeof(volume_name_buffer),
                ctypes.byref(serial_number),
                ctypes.byref(max_component_length),
                ctypes.byref(file_system_flags),
                file_system_name_buffer,
                ctypes.sizeof(file_system_name_buffer)
            )
            
            if result:
                return volume_name_buffer.value or ""
            return ""
        
        except Exception as e:
            logger.warning(f"获取卷标失败: {e}")
            return ""
    
    def get_drive_info(self, letter):
        """
        获取指定盘符的信息
        
        Args:
            letter: 盘符字母
            
        Returns:
            dict: 盘符信息字典，不存在则返回None
        """
        drives = self.get_all_drives()
        for drive in drives:
            if drive['letter'].upper() == letter.upper():
                return drive
        return None
    
    def refresh(self):
        """刷新盘符信息"""
        self._drives_cache = None
        return self.get_all_drives(refresh=True)
    
    def is_valid_drive(self, letter):
        """
        检查盘符是否有效
        
        Args:
            letter: 盘符字母
            
        Returns:
            bool: 是否有效
        """
        return self.get_drive_info(letter) is not None
    
    def get_default_selected_drives(self):
        """
        获取默认选中的盘符（C盘）
        
        Returns:
            list: 默认选中的盘符字母列表
        """
        drives = self.get_all_drives()
        for drive in drives:
            if drive['letter'].upper() == 'C':
                return ['C']
        
        # 如果没有C盘，返回第一个可用盘符
        if drives:
            return [drives[0]['letter']]
        return []
    
    @staticmethod
    def format_size(size_bytes):
        """
        格式化文件大小显示
        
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

