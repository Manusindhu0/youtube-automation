@echo off
title AutoContentBot v1.0
echo.
cd /d "%~dp0"
python main.py %*
echo.
pause
