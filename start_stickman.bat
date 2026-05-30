@echo off
title ASCII Strickmaennchen Engine
echo Pruefe Python...
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo FEHLER: Python nicht gefunden!
    echo Bitte Python von https://python.org installieren.
    pause
    exit /b 1
)
echo Installiere windows-curses falls noetig...
pip install windows-curses -q
echo Starte Engine...
python stickman_final.py
pause
