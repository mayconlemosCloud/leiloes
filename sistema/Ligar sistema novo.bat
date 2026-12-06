@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sistema.ps1" ligar
timeout /t 5 >nul
