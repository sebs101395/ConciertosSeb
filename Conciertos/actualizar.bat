@echo off
title Rastreador de Conciertos - Actualizador
echo ======================================================
echo    Iniciando actualizacion de conciertos...
echo ======================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tracker.ps1" %*
echo.
echo Presiona cualquier tecla para salir...
pause >nul
