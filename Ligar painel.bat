@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0painel.ps1" ligar
timeout /t 4 >nul
