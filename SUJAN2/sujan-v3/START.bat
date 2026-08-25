@echo off
echo ========================================
echo   Sujan Dry Fruits WhatsApp Bot
echo ========================================
echo.

echo [1/2] Starting Python Bot...
start "Python Bot" cmd /k "cd /d %~dp0python && python bot.py"

timeout /t 3 /nobreak >nul

echo [2/2] Starting WhatsApp Bridge...
start "WhatsApp Bridge" cmd /k "cd /d %~dp0bridge && node bridge.js"

echo.
echo ✅ Both servers started!
echo.
echo Python Bot  → http://127.0.0.1:5000
echo WA Bridge   → http://127.0.0.1:5001
echo.
echo 📱 Check the Bridge window for QR code.
echo    Open qr.png file and scan with WhatsApp.
echo.
pause
