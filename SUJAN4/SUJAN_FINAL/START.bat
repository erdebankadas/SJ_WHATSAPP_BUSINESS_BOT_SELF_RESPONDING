@echo off
title Sujan Dry Fruits Bot
color 0A

echo.
echo  ============================================
echo    SUJAN DRY FRUITS — WhatsApp Bot
echo  ============================================
echo.

echo  [1/2] Starting Python Bot (port 5000)...
start "Python Bot - Sujan" cmd /k "cd /d %~dp0python && python bot.py"

echo  Waiting for Python to start...
timeout /t 4 /nobreak >nul

echo  [2/2] Starting WhatsApp Bridge (port 5001)...
start "WhatsApp Bridge - Sujan" cmd /k "cd /d %~dp0bridge && node bridge.js"

echo.
echo  ============================================
echo  Both servers started!
echo.
echo  Python Bot  →  http://127.0.0.1:5000
echo  WA Bridge   →  http://127.0.0.1:5001
echo.
echo  Check the Bridge window for QR code.
echo  Open bridge\qr.png and scan with WhatsApp.
echo  ============================================
echo.
pause
