@echo off
chcp 65001 >nul
cd /d "%~dp0"
python scripts\new_post.py %*
echo.
pause
