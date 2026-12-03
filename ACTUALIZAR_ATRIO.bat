@echo off
chcp 65001 >nul
title ATRIO - Actualizacion
cd /d "%~dp0"

echo ============================================================
echo   Actualizacion de ATRIO
echo   1. Se creara un respaldo automatico antes de continuar.
echo   2. Se actualizaran las dependencias.
echo ============================================================
echo.
pause

call RESPALDAR_ATRIO.bat

echo.
echo Actualizando dependencias ...
".venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt
if errorlevel 1 (
  echo [ERROR] Fallo la actualizacion. Tu respaldo esta en la carpeta respaldos.
  pause
  exit /b 1
)

echo.
echo Verificando integridad ...
".venv\Scripts\python.exe" verificar_instalacion.py
echo.
echo Actualizacion terminada. Abre ATRIO con INICIAR_ATRIO.bat
pause
