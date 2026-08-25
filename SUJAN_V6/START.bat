@echo off
title Sujan Dry Fruits Bot v6
color 0A
echo.
echo  ============================================
echo    SUJAN DRY FRUITS - WhatsApp Bot v6
echo  ============================================
echo.
echo  [1/2] Starting Python Bot...
start "Python Bot - Sujan" cmd /k "cd /d %~dp0python && python bot.py"
timeout /t 4 /nobreak >nul
echo  [2/2] Starting WhatsApp Bridge...
start "WhatsApp Bridge - Sujan" cmd /k "cd /d %~dp0bridge && node bridge.js"
echo.
echo  Both started! Check Bridge window for QR.
echo  Open bridge\qr.png and scan with WhatsApp.
echo.
pause
