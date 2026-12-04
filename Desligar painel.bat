@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0painel.ps1" desligar
timeout /t 4 >nul
