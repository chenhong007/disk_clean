@echo off
chcp 65001 >nul
echo 正在启动轻速清理...
cd /d "%~dp0"
python main.py
pause

