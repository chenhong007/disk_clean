#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 配置文件
"""

import os

# 应用程序版本
VERSION = "1.0.0"

# 应用程序名称
APP_NAME = "轻速清理"

# 窗口尺寸
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700
WINDOW_MIN_WIDTH = 900
WINDOW_MIN_HEIGHT = 600

# 首次启动标记文件
FIRST_LAUNCH_FILE = ".first_launch_completed"

# 默认配置
DEFAULT_CONFIG = {
    # 安全选项
    "simulate_mode": False,      # 模拟模式（不实际删除文件）
    "backup_files": True,        # 删除前备份文件
    
    # 界面选项
    "language": "zh_CN",         # 界面语言
    "theme": "light",            # 界面主题
    
    # 高级选项
    "scan_depth": 10,            # 扫描深度（目录层级）
    "min_file_size": 0,          # 最小文件大小（字节）
    "large_file_threshold": 100 * 1024 * 1024,  # 大文件阈值（100MB）
    "max_backup_size": 1073741824,  # 最大备份大小（1GB）
    "max_backups": 5             # 保留的最大备份数量
}

# 安全路径列表 - 这些路径不会被扫描或清理
SAFE_PATHS = [
    # 系统关键目录
    "Windows\\System32",
    "Windows\\SysWOW64",
    "Windows\\WinSxS",
    "Program Files",
    "Program Files (x86)",
    # 用户重要目录
    "Users\\*\\Desktop",
    "Users\\*\\Documents",
    "Users\\*\\Pictures",
    "Users\\*\\Videos",
    "Users\\*\\Music",
]

# 清理项分类定义
CLEAN_CATEGORIES = {
    "system_junk": {
        "name": "系统垃圾类",
        "items": {
            "temp": {
                "name": "临时文件",
                "description": "系统和用户临时文件夹中的文件",
                "paths": ["%TEMP%", "Windows\\Temp"]
            },
            "recycle": {
                "name": "回收站文件",
                "description": "回收站中的所有文件",
                "paths": ["$Recycle.Bin"]
            },
            "logs": {
                "name": "日志文件",
                "description": ".log、.etl等日志文件",
                "paths": ["Windows\\Logs", "Windows\\debug"]
            },
            "browser_cache": {
                "name": "浏览器缓存",
                "description": "Edge/Chrome/Firefox默认缓存目录",
                "paths": []  # 动态获取
            },
            "thumbnails": {
                "name": "缩略图缓存",
                "description": "Windows资源管理器缩略图缓存",
                "paths": ["%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer"]
            },
            "updates": {
                "name": "Windows更新缓存",
                "description": "Windows更新下载的临时文件",
                "paths": ["Windows\\SoftwareDistribution\\Download"]
            },
            "prefetch": {
                "name": "预读取文件",
                "description": "Windows预读取缓存文件",
                "paths": ["Windows\\Prefetch"]
            },
            "error_reports": {
                "name": "错误报告",
                "description": "Windows错误报告文件",
                "paths": ["ProgramData\\Microsoft\\Windows\\WER"]
            },
            "memory_dumps": {
                "name": "内存转储文件",
                "description": "系统崩溃时生成的内存转储文件",
                "paths": ["Windows\\Minidump", "Windows\\MEMORY.DMP"]
            }
        }
    },
    "full_disk_scan": {
        "name": "全盘清理类",
        "items": {
            "junk_tmp": {
                "name": ".tmp临时文件",
                "description": "全盘扫描.tmp/.temp临时文件",
                "extensions": [".tmp", ".temp", ".~tmp"]
            },
            "junk_cache": {
                "name": ".cache缓存文件",
                "description": "全盘扫描.cache缓存文件",
                "extensions": [".cache"]
            },
            "junk_msp": {
                "name": ".msp安装补丁",
                "description": "全盘扫描.msp/.msi安装补丁文件",
                "extensions": [".msp"]
            },
            "junk_bak": {
                "name": "备份文件",
                "description": "全盘扫描.bak/.old备份文件",
                "extensions": [".bak", ".old", ".backup"]
            },
            "junk_log": {
                "name": "日志文件",
                "description": "全盘扫描.log日志文件",
                "extensions": [".log"]
            }
        }
    },
    "redundant_files": {
        "name": "冗余文件类",
        "items": {
            "empty_folders": {
                "name": "空文件夹",
                "description": "指定盘符下无内容的文件夹",
                "paths": []  # 动态扫描
            },
            "large_files": {
                "name": "大文件筛选",
                "description": "超过100MB的大文件（可自定义阈值）",
                "paths": []  # 动态扫描
            },
            "duplicate_files": {
                "name": "重复文件",
                "description": "按名称/大小/MD5识别的重复文件",
                "paths": []  # 动态扫描
            },
            "old_windows": {
                "name": "旧Windows文件",
                "description": "Windows.old等系统升级残留文件",
                "paths": ["Windows.old", "$Windows.~BT", "$Windows.~WS"]
            },
            "installer_cache": {
                "name": "安装程序缓存",
                "description": "超过30天的安装程序缓存文件",
                "paths": ["Windows\\Installer", "ProgramData\\Package Cache"]
            }
        }
    },
    "advanced_clean": {
        "name": "高级清理类",
        "items": {
            "restore_points": {
                "name": "系统还原点",
                "description": "删除所有系统还原点（需管理员权限）",
                "paths": [],
                "requires_admin": True
            },
            "custom_paths": {
                "name": "自定义清理路径",
                "description": "通过settings.json配置的自定义清理路径",
                "paths": []
            }
        }
    },
    "system_tools": {
        "name": "系统工具集成",
        "items": {
            "disk_cleanup": {
                "name": "Windows磁盘清理",
                "description": "打开系统自带的磁盘清理工具(cleanmgr)",
                "tool": "cleanmgr"
            },
            "storage_settings": {
                "name": "Windows存储设置",
                "description": "打开Windows存储感知设置页面",
                "tool": "ms-settings:storagesense"
            },
            "disk_analyzer": {
                "name": "磁盘空间分析",
                "description": "打开SpaceSniffer或资源管理器分析磁盘",
                "tool": "spacesniffer"
            },
            "memory_optimize": {
                "name": "内存优化",
                "description": "释放系统内存，优化运行速度",
                "tool": "memory"
            }
        }
    }
}

# 可清理的文件类型
CLEANABLE_FILE_TYPES = {
    "temp": [".tmp", ".temp", ".~mp", ".bak", ".old"],
    "logs": [".log", ".etl", ".dmp", ".txt"],
    "cache": [".cache", ".dat"],
    "thumbnails": [".db"],
    "updates": [".cab", ".msu", ".msp"]
}

# 全盘扫描文件类型
FULL_DISK_SCAN_EXTENSIONS = {
    "junk_tmp": [".tmp", ".temp", ".~tmp"],
    "junk_cache": [".cache"],
    "junk_msp": [".msp"],
    "junk_bak": [".bak", ".old", ".backup"],
    "junk_log": [".log"]
}

# 全盘扫描排除目录 - 这些目录不进行全盘扫描
FULL_DISK_SCAN_EXCLUDE_DIRS = [
    "Windows",
    "Program Files",
    "Program Files (x86)",
    "$Recycle.Bin",
    "System Volume Information",
    "Recovery",
    "PerfLogs",
    "ProgramData\\Microsoft\\Windows Defender",
]

# 临时文件路径
TEMP_PATHS = [
    "%TEMP%",
    "Windows\\Temp",
    "%LOCALAPPDATA%\\Temp"
]

# 浏览器缓存路径
BROWSER_CACHE_PATHS = {
    "chrome": "%LOCALAPPDATA%\\Google\\Chrome\\User Data\\Default\\Cache",
    "edge": "%LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\Default\\Cache",
    "firefox": "%APPDATA%\\Mozilla\\Firefox\\Profiles"
}

# 系统日志路径
SYSTEM_LOG_PATHS = [
    "Windows\\Logs",
    "Windows\\debug"
]

# Windows更新缓存路径
WINDOWS_UPDATE_PATHS = [
    "Windows\\SoftwareDistribution\\Download",
    "Windows\\SoftwareDistribution\\DataStore"
]

# 缩略图缓存路径
THUMBNAIL_CACHE_PATHS = [
    "%LOCALAPPDATA%\\Microsoft\\Windows\\Explorer"
]

# 磁盘类型过滤（排除这些类型）
EXCLUDED_DRIVE_TYPES = [
    0,  # DRIVE_UNKNOWN
    1,  # DRIVE_NO_ROOT_DIR
    4,  # DRIVE_REMOTE (网络驱动器)
    5,  # DRIVE_CDROM
]

# 使用须知文本
USAGE_NOTICE = """
欢迎使用轻速清理！

使用须知：
1. 本工具用于清理Windows系统中的冗余文件，释放磁盘空间。
2. 所有清理项默认未勾选，请根据需要手动选择清理范围。
3. 清理前请仔细确认扫描结果，避免误删重要文件。
4. 建议启用"删除前备份"功能，以便在需要时恢复文件。
5. 本工具会自动跳过系统关键目录，但仍建议谨慎操作。

安全提示：
- 请勿清理正在使用的程序相关文件
- 清理前请保存所有未保存的工作
- 如有疑问，请使用"模拟模式"先行预览

点击"我已阅读"继续使用本工具。
"""

