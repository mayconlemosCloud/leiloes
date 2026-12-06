@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sistema.ps1" desligar
timeout /t 5 >nul
