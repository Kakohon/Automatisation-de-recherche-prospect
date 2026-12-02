@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yallah Services - Test Gmail
echo.
where py >nul 2>nul
if not errorlevel 1 (
    py -3 tester_gmail.py
) else (
    python tester_gmail.py
)
echo.
pause >nul
