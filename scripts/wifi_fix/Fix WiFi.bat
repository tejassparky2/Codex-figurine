@echo off
rem Brings the Wi-Fi card back. With the auto fix installed no question is asked; without it Windows asks for administrator rights.
schtasks /run /tn "WiFiFix-Now" >nul 2>&1 && (echo Wi-Fi fix started, see the other window. & timeout /t 5 >nul & exit /b)
powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"%~dp0wifi_fix.ps1\" -Mode now'"
