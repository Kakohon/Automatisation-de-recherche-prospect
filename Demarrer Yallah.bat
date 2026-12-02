@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yallah Services
echo.
where py >nul 2>nul
if not errorlevel 1 (
    py -3 demarrer_local.py
) else (
    python demarrer_local.py
)
echo.
echo Le serveur est arrete.
pause >nul
