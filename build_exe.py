#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
轻速清理 - EXE打包脚本
打包为绿色免安装的单个EXE文件
"""

import os
import shutil
import subprocess
import sys


def build_exe():
    """使用PyInstaller打包应用为EXE文件"""
    print("=" * 60)
    print("轻速清理 - EXE打包脚本")
    print("=" * 60)
    print()
    
    # 检查PyInstaller是否安装
    try:
        import PyInstaller
        print(f"PyInstaller版本: {PyInstaller.__version__}")
    except ImportError:
        print("错误: PyInstaller未安装")
        print("请运行: pip install pyinstaller")
        return False
    
    # 创建输出目录
    if not os.path.exists('dist'):
        os.makedirs('dist')
    
    # 清理旧的构建文件
    if os.path.exists('build'):
        print("清理旧的构建文件...")
        shutil.rmtree('build')
    
    # 检查图标文件
    icon_path = 'icons/cleaner.ico'
    icon_arg = f'--icon={icon_path}' if os.path.exists(icon_path) else ''
    
    print("开始打包...")
    print()
    
    # PyInstaller打包命令
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--name=轻速清理',
        '--onefile',           # 打包为单个文件
        '--windowed',          # 无控制台窗口
        '--noconfirm',         # 不询问覆盖
        '--clean',             # 清理临时文件
        # '--strip',           # 移除调试符号（Windows无strip命令，跳过）
        # '--noupx',           # 如果系统安装了UPX，可注释掉以启用压缩
    ]
    
    # 添加图标
    if icon_arg:
        cmd.append(icon_arg)
    
    # 添加隐藏导入（确保所有模块都被包含）
    hidden_imports = [
        '--hidden-import=tkinter',
        '--hidden-import=tkinter.ttk',
        '--hidden-import=tkinter.messagebox',
        '--hidden-import=tkinter.filedialog',
        '--hidden-import=logging',
        '--hidden-import=threading',
        '--hidden-import=queue',
        '--hidden-import=hashlib',
        '--hidden-import=ctypes',
        '--hidden-import=shutil',
        '--hidden-import=glob',
        '--hidden-import=datetime',
        '--hidden-import=fnmatch',
        '--hidden-import=string',
        '--hidden-import=tempfile',
        '--hidden-import=concurrent',
        '--hidden-import=concurrent.futures',
        '--hidden-import=subprocess',
        '--hidden-import=json',
        '--hidden-import=collections',
        '--hidden-import=typing',
    ]
    cmd.extend(hidden_imports)
    
    # 添加数据文件
    if os.path.exists('icons'):
        if sys.platform.startswith('win'):
            cmd.append('--add-data=icons;icons')
        else:
            cmd.append('--add-data=icons:icons')
    
    # 排除不需要的模块（减小体积，加快启动）
    excludes = [
        '--exclude-module=numpy',
        '--exclude-module=pandas',
        '--exclude-module=matplotlib',
        '--exclude-module=scipy',
        '--exclude-module=PIL',
        '--exclude-module=cv2',
        '--exclude-module=tensorflow',
        '--exclude-module=torch',
        '--exclude-module=PyQt5',
        '--exclude-module=PySide2',
        '--exclude-module=PySide6',
        '--exclude-module=PyQt6',
        '--exclude-module=wx',
        '--exclude-module=pytest',
        '--exclude-module=unittest',
        '--exclude-module=setuptools',
        '--exclude-module=pip',
        '--exclude-module=wheel',
        '--exclude-module=pkg_resources',
        '--exclude-module=distutils',
        '--exclude-module=email',
        '--exclude-module=html',
        '--exclude-module=http',
        '--exclude-module=xml',
        '--exclude-module=pydoc',
        '--exclude-module=doctest',
        '--exclude-module=argparse',
        '--exclude-module=bdb',
        '--exclude-module=pdb',
        '--exclude-module=multiprocessing',
        '--exclude-module=asyncio',
        '--exclude-module=sqlite3',
        '--exclude-module=ssl',
        '--exclude-module=ftplib',
        '--exclude-module=imaplib',
        '--exclude-module=nntplib',
        '--exclude-module=poplib',
        '--exclude-module=smtplib',
        '--exclude-module=telnetlib',
        '--exclude-module=cgi',
        '--exclude-module=cgitb',
        '--exclude-module=webbrowser',
        '--exclude-module=wsgiref',
        '--exclude-module=xmlrpc',
        '--exclude-module=lib2to3',
        '--exclude-module=tkinter.test',
        '--exclude-module=test',
        '--exclude-module=idlelib',
    ]
    cmd.extend(excludes)
    
    # Enable bytecode optimization for faster startup
    cmd.append('--optimize=2')
    
    # 主脚本
    cmd.append('main.py')
    
    print("执行命令:")
    print(' '.join(cmd))
    print()
    
    # 执行打包
    result = subprocess.call(cmd)
    
    if result != 0:
        print()
        print("打包失败！")
        return False
    
    print()
    print("=" * 60)
    print("打包完成！")
    print("=" * 60)
    
    # 检查输出文件
    exe_path = os.path.join('dist', '轻速清理.exe')
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"EXE文件: {os.path.abspath(exe_path)}")
        print(f"文件大小: {size_mb:.2f} MB")
        
        if size_mb > 10:
            print()
            print("[!] 警告: 文件大小超过10MB，可能需要进一步优化")
        else:
            print()
            print("[OK] 文件大小符合要求 (<=10MB)")
    else:
        print("警告: 未找到输出文件")
    
    # 创建使用说明
    readme_path = os.path.join('dist', '使用说明.txt')
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write("""轻速清理 - 使用说明
=====================

【功能说明】
轻速清理是一款面向Windows用户的绿色免安装文件清理工具。
支持多盘符选择、可视化清理项勾选、扫描预览、一键清理等功能。

【使用方法】
1. 双击"轻速清理.exe"启动程序
2. 在左侧选择需要清理的盘符（默认选中C盘）
3. 在中间区域勾选需要清理的项目类别
4. 点击"扫描系统"按钮开始扫描
5. 扫描完成后，点击"一键清理"进行清理
6. 清理前建议勾选"删除前备份"选项

【安全提示】
- 所有清理项默认未勾选，请根据需要手动选择
- 建议先使用"模拟模式"预览清理效果
- 清理前请保存所有未保存的工作
- 程序会自动跳过系统关键目录

【常见问题】
Q: 为什么有些文件无法删除？
A: 可能是文件被其他程序占用，或者没有足够的权限。

Q: 清理后能恢复吗？
A: 如果勾选了"删除前备份"选项，可以通过备份管理功能恢复。

Q: 程序安全吗？
A: 本程序绿色免安装，不写入注册表，不收集隐私数据。

【版权信息】
轻速清理 - Windows文件绿色清理工具
版本: 1.0.0
""")
    
    print(f"已创建使用说明: {os.path.abspath(readme_path)}")
    
    # 创建ZIP压缩包
    try:
        zip_name = '轻速清理_v1.0.0'
        
        # 创建临时目录
        temp_dir = os.path.join('dist', zip_name)
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        os.makedirs(temp_dir)
        
        # 复制文件
        shutil.copy(exe_path, temp_dir)
        shutil.copy(readme_path, temp_dir)
        
        # 创建ZIP
        shutil.make_archive(os.path.join('dist', zip_name), 'zip', 'dist', zip_name)
        
        # 清理临时目录
        shutil.rmtree(temp_dir)
        
        zip_path = os.path.join('dist', f'{zip_name}.zip')
        if os.path.exists(zip_path):
            zip_size = os.path.getsize(zip_path) / (1024 * 1024)
            print(f"已创建ZIP文件: {os.path.abspath(zip_path)}")
            print(f"ZIP文件大小: {zip_size:.2f} MB")
    except Exception as e:
        print(f"创建ZIP文件失败: {e}")
    
    print()
    print("打包流程完成！")
    return True


def clean_build():
    """清理构建文件"""
    print("清理构建文件...")
    
    dirs_to_clean = ['build', '__pycache__']
    files_to_clean = ['*.spec']
    
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"已删除: {dir_name}")
    
    import glob
    for pattern in files_to_clean:
        for file in glob.glob(pattern):
            os.remove(file)
            print(f"已删除: {file}")
    
    print("清理完成！")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'clean':
        clean_build()
    else:
        build_exe()

