@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yallah Services - Verification
echo.
where py >nul 2>nul
if not errorlevel 1 (
    py -3 demarrer_local.py --check
) else (
    python demarrer_local.py --check
)
echo.
pause >nul
