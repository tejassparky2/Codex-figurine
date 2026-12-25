@echo off
rem Installs the auto fix: Windows starts it by itself when the Wi-Fi card crashes.
powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"%~dp0wifi_fix.ps1\" -Mode install'"
