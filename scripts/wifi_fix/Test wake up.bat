@echo off
rem The PC goes off for about 2 minutes and must come back by itself. Stay next to it the first time.
powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"%~dp0wifi_fix.ps1\" -Mode testwake'"
