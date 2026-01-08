# 轻速清理 (LightSpeedCleaner)

<p align="center">
  <img src="icons/cleaner.png" alt="轻速清理" width="128" height="128">
</p>

<p align="center">
  <strong>Windows 文件绿色清理工具</strong>
</p>

<p align="center">
  <a href="#功能特性">功能特性</a> •
  <a href="#快速开始">快速开始</a> •
  <a href="#使用说明">使用说明</a> •
  <a href="#开发指南">开发指南</a> •
  <a href="#许可证">许可证</a>
</p>

---

## 简介

**轻速清理** 是一款面向 Windows 用户的绿色免安装文件清理工具。无需安装、无需管理员权限（核心功能），支持可视化勾选清理项，一键清理指定盘符的冗余文件，提升系统运行效率。

### 核心优势

- 🟢 **绿色免安装** - 单个 EXE 文件，双击即用，无注册表写入
- 🔒 **安全可控** - 所有清理项默认未勾选，内置敏感目录白名单保护
- 🖥️ **可视化操作** - 直观的图形界面，支持扫描预览和一键清理
- 🚀 **轻量高效** - 运行内存占用 ≤100MB，启动速度 ≤3秒
- 🔐 **隐私保护** - 不收集隐私数据，无广告，无捆绑

### 软件截图

<p align="center">
  <img src="image.png" alt="软件界面截图" width="800">
</p>

## 功能特性

### 系统垃圾清理

| 清理项 | 说明 |
|--------|------|
| 用户临时文件 | 清理 %TEMP% 目录 |
| 系统临时文件 | 清理 C:\Windows\Temp |
| 预取文件 | 清理 C:\Windows\Prefetch |
| Windows更新缓存 | 清理 SoftwareDistribution\Download |
| 系统日志 | 清理 C:\Windows\Logs |
| 回收站 | 清空系统回收站 |

### 浏览器缓存清理

- ✅ Google Chrome 缓存
- ✅ Microsoft Edge 缓存
- ✅ Mozilla Firefox 缓存

### 全盘垃圾扫描

- `.tmp` 临时文件
- `.cache` 缓存文件
- `.msp` 安装包补丁
- `.bak` 备份文件
- `.log` 日志文件

### 冗余文件处理

- 🗂️ 空文件夹清理
- 📦 大文件筛选（可自定义阈值）
- 🔄 重复文件查找（MD5/名称/大小识别）

### 高级功能

- 🔧 系统还原点清理
- 💾 内存优化
- 📁 用户自定义清理路径（settings.json 配置）
- 🛠️ 集成系统工具（磁盘清理、存储设置、磁盘分析）

## 快速开始

### 直接使用

1. 下载 `轻速清理.exe` 文件
2. 双击运行，无需安装
3. 选择盘符和清理项
4. 点击"扫描系统"预览
5. 确认后点击"一键清理"

### 从源码运行

```bash
# 克隆仓库
git clone https://github.com/yourusername/LightSpeedCleaner.git
cd LightSpeedCleaner

# 直接运行（使用Python标准库，无需额外依赖）
python main.py
```

### 打包 EXE

```bash
# 安装 PyInstaller
pip install pyinstaller

# 使用打包脚本
python build_exe.py
```

## 使用说明

### 界面布局

- **左侧区域** - 盘符选择（显示盘符名称、总大小、可用空间）
- **中间区域** - 清理项分类列表（系统垃圾、冗余文件等）
- **右侧区域** - 操作按钮和进度展示

### 操作流程

1. **选择盘符** - 默认选中 C 盘，可多选其他盘符
2. **勾选清理项** - 根据需要选择要清理的项目类别
3. **扫描预览** - 点击"扫描系统"查看可清理的文件数量和大小
4. **执行清理** - 确认无误后点击"一键清理"

### 安全建议

- ⚠️ 所有清理项默认未勾选，请根据需要手动选择
- 💡 建议先使用"模拟模式"预览清理效果
- 📋 清理前请保存所有未保存的工作
- ✅ 建议勾选"删除前备份"选项以便恢复

## 系统要求

- **操作系统**: Windows 7/8/10/11（32位/64位）
- **Python**: 3.8+（仅源码运行需要）
- **内存**: ≥512MB RAM
- **磁盘**: ≥50MB 可用空间

## 开发指南

### 项目结构

```
LightSpeedCleaner/
├── main.py              # 主程序入口和GUI
├── config.py            # 配置文件
├── cleaner_logic.py     # 清理逻辑核心
├── disk_manager.py      # 磁盘管理模块
├── log_manager.py       # 日志管理模块
├── duplicate_finder.py  # 重复文件查找
├── backup_manager.py    # 备份管理
├── advanced_cleaner.py  # 高级清理功能
├── build_exe.py         # EXE打包脚本
├── settings.json        # 用户配置
├── icons/               # 图标资源
│   ├── cleaner.ico
│   └── cleaner.png
├── dist/                # 打包输出目录
│   ├── 轻速清理.exe
│   └── 使用说明.txt
└── README.md
```

### 技术栈

- **语言**: Python 3.8+
- **GUI框架**: tkinter (Python 标准库)
- **打包工具**: PyInstaller

### 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交 Pull Request

## 常见问题

**Q: 为什么有些文件无法删除？**
> A: 可能是文件被其他程序占用，或者没有足够的权限。程序会自动跳过并记录到日志。

**Q: 清理后能恢复吗？**
> A: 如果勾选了"删除前备份"选项，可以通过备份管理功能恢复。

**Q: 程序安全吗？**
> A: 本程序绿色免安装，不写入注册表，不收集隐私数据，代码开源可审查。

**Q: 会被杀毒软件误报吗？**
> A: 由于 PyInstaller 打包特性，部分杀毒软件可能会误报。您可以选择从源码运行或添加白名单。

## 更新日志

### v1.0.0 (2026-01-08)

- 🎉 首次发布
- ✅ 实现所有核心清理功能
- ✅ 支持系统垃圾、浏览器缓存、全盘扫描
- ✅ 支持空文件夹、大文件、重复文件处理
- ✅ 集成高级清理和系统工具

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 致谢

感谢所有为本项目做出贡献的开发者！

---

<p align="center">
  Made with ❤️ for Windows Users
</p>

