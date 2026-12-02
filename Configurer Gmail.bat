@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yallah Services - Configuration Gmail
echo.
where py >nul 2>nul
if not errorlevel 1 (
    py -3 configurer_gmail.py
) else (
    python configurer_gmail.py
)
echo.
echo Appuyez sur une touche pour fermer cette fenetre.
pause >nul
