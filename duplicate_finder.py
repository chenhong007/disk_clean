#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - 重复文件检测模块
"""

import os
import hashlib
import logging
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger('LightSpeedCleaner.DuplicateFinder')


class DuplicateFinder:
    """重复文件检测器"""
    
    def __init__(self, min_size=1024, max_workers=4):
        """
        初始化重复文件检测器
        
        Args:
            min_size: 最小文件大小（字节），小于此大小的文件不检测
            max_workers: 并发工作线程数
        """
        self.min_size = min_size
        self.max_workers = max_workers
        self._cancel_flag = False
        self._pause_flag = False
    
    def find_by_name(self, paths, progress_callback=None):
        """
        按文件名查找重复文件
        
        Args:
            paths: 要扫描的路径列表
            progress_callback: 进度回调函数 callback(current, total, message)
            
        Returns:
            list: 重复文件组列表，每组是同名文件的列表
        """
        self._cancel_flag = False
        name_groups = defaultdict(list)
        total_files = 0
        processed = 0
        
        # 第一遍：收集所有文件
        all_files = []
        for path in paths:
            if self._cancel_flag:
                break
            if os.path.isdir(path):
                for root, _, files in os.walk(path):
                    if self._cancel_flag:
                        break
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            if os.path.isfile(file_path):
                                size = os.path.getsize(file_path)
                                if size >= self.min_size:
                                    all_files.append((file, file_path, size))
                        except (PermissionError, OSError):
                            pass
        
        total_files = len(all_files)
        
        # 按文件名分组
        for name, path, size in all_files:
            if self._cancel_flag:
                break
            
            while self._pause_flag:
                pass  # 等待暂停解除
            
            name_groups[name.lower()].append({
                'path': path,
                'size': size,
                'name': name
            })
            
            processed += 1
            if progress_callback and processed % 100 == 0:
                progress_callback(processed, total_files, f"正在分析: {name}")
        
        # 过滤出有重复的组
        duplicates = []
        for name, files in name_groups.items():
            if len(files) > 1:
                duplicates.append(files)
        
        logger.info(f"按文件名查找完成: 共{len(duplicates)}组重复文件")
        return duplicates
    
    def find_by_size(self, paths, progress_callback=None):
        """
        按文件大小查找重复文件
        
        Args:
            paths: 要扫描的路径列表
            progress_callback: 进度回调函数
            
        Returns:
            list: 重复文件组列表
        """
        self._cancel_flag = False
        size_groups = defaultdict(list)
        total_files = 0
        processed = 0
        
        # 收集所有文件
        all_files = []
        for path in paths:
            if self._cancel_flag:
                break
            if os.path.isdir(path):
                for root, _, files in os.walk(path):
                    if self._cancel_flag:
                        break
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            if os.path.isfile(file_path):
                                size = os.path.getsize(file_path)
                                if size >= self.min_size:
                                    all_files.append((file_path, size))
                        except (PermissionError, OSError):
                            pass
        
        total_files = len(all_files)
        
        # 按大小分组
        for path, size in all_files:
            if self._cancel_flag:
                break
            
            while self._pause_flag:
                pass
            
            size_groups[size].append({
                'path': path,
                'size': size,
                'name': os.path.basename(path)
            })
            
            processed += 1
            if progress_callback and processed % 100 == 0:
                progress_callback(processed, total_files, f"正在分析大小: {path}")
        
        # 过滤出有重复的组
        duplicates = []
        for size, files in size_groups.items():
            if len(files) > 1:
                duplicates.append(files)
        
        logger.info(f"按大小查找完成: 共{len(duplicates)}组重复文件")
        return duplicates
    
    def find_by_md5(self, paths, progress_callback=None):
        """
        按MD5哈希查找重复文件（最准确但最慢）
        
        Args:
            paths: 要扫描的路径列表
            progress_callback: 进度回调函数
            
        Returns:
            list: 重复文件组列表
        """
        self._cancel_flag = False
        
        # 先按大小分组，减少MD5计算量
        size_groups = defaultdict(list)
        
        # 收集所有文件
        for path in paths:
            if self._cancel_flag:
                break
            if os.path.isdir(path):
                for root, _, files in os.walk(path):
                    if self._cancel_flag:
                        break
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            if os.path.isfile(file_path):
                                size = os.path.getsize(file_path)
                                if size >= self.min_size:
                                    size_groups[size].append(file_path)
                        except (PermissionError, OSError):
                            pass
        
        # 只对同大小文件计算MD5
        potential_duplicates = []
        for size, files in size_groups.items():
            if len(files) > 1:
                potential_duplicates.extend([(f, size) for f in files])
        
        total_files = len(potential_duplicates)
        processed = 0
        
        if progress_callback:
            progress_callback(0, total_files, "开始计算文件哈希...")
        
        # 计算MD5并分组
        md5_groups = defaultdict(list)
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self._calculate_md5, f): (f, s) 
                for f, s in potential_duplicates
            }
            
            for future in as_completed(future_to_file):
                if self._cancel_flag:
                    executor.shutdown(wait=False)
                    break
                
                while self._pause_flag:
                    pass
                
                file_path, size = future_to_file[future]
                try:
                    md5_hash = future.result()
                    if md5_hash:
                        md5_groups[md5_hash].append({
                            'path': file_path,
                            'size': size,
                            'name': os.path.basename(file_path),
                            'md5': md5_hash
                        })
                except Exception as e:
                    logger.warning(f"计算MD5失败 {file_path}: {e}")
                
                processed += 1
                if progress_callback and processed % 10 == 0:
                    progress_callback(processed, total_files, f"计算哈希: {os.path.basename(file_path)}")
        
        # 过滤出有重复的组
        duplicates = []
        for md5_hash, files in md5_groups.items():
            if len(files) > 1:
                duplicates.append(files)
        
        logger.info(f"按MD5查找完成: 共{len(duplicates)}组重复文件")
        return duplicates
    
    def _calculate_md5(self, file_path, chunk_size=8192):
        """
        计算文件的MD5哈希值
        
        Args:
            file_path: 文件路径
            chunk_size: 读取块大小
            
        Returns:
            str: MD5哈希值，失败返回None
        """
        try:
            md5_hash = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(chunk_size), b''):
                    if self._cancel_flag:
                        return None
                    md5_hash.update(chunk)
            return md5_hash.hexdigest()
        except (PermissionError, OSError, IOError) as e:
            logger.warning(f"无法读取文件 {file_path}: {e}")
            return None
    
    def cancel(self):
        """取消当前操作"""
        self._cancel_flag = True
    
    def pause(self):
        """暂停当前操作"""
        self._pause_flag = True
    
    def resume(self):
        """恢复当前操作"""
        self._pause_flag = False
    
    def is_paused(self):
        """是否已暂停"""
        return self._pause_flag
    
    def is_cancelled(self):
        """是否已取消"""
        return self._cancel_flag
    
    @staticmethod
    def get_total_size(duplicate_groups):
        """
        计算重复文件组的总大小（排除每组保留一个）
        
        Args:
            duplicate_groups: 重复文件组列表
            
        Returns:
            int: 可释放的总大小（字节）
        """
        total = 0
        for group in duplicate_groups:
            if len(group) > 1:
                # 每组保留一个，计算其余文件的大小
                sizes = [f['size'] for f in group]
                total += sum(sizes) - max(sizes)  # 保留最大的那个
        return total
    
    @staticmethod
    def get_recommended_to_delete(duplicate_groups):
        """
        获取建议删除的文件列表（每组保留修改时间最新的）
        
        Args:
            duplicate_groups: 重复文件组列表
            
        Returns:
            list: 建议删除的文件信息列表
        """
        to_delete = []
        
        for group in duplicate_groups:
            if len(group) < 2:
                continue
            
            # 获取每个文件的修改时间
            files_with_time = []
            for f in group:
                try:
                    mtime = os.path.getmtime(f['path'])
                    files_with_time.append((f, mtime))
                except OSError:
                    files_with_time.append((f, 0))
            
            # 按修改时间排序，保留最新的
            files_with_time.sort(key=lambda x: x[1], reverse=True)
            
            # 添加除第一个外的所有文件到删除列表
            for f, _ in files_with_time[1:]:
                to_delete.append(f)
        
        return to_delete

