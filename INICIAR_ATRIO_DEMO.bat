@echo off
chcp 65001 >nul
title ATRIO - Modo demostracion
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] ATRIO no esta instalado. Ejecuta primero INSTALAR_ATRIO.bat
  pause
  exit /b 1
)

REM Datos ficticios aislados en datos_demo: nunca toca datos reales.
if not exist "datos_demo" (
  echo Preparando datos de demostracion ...
  ".venv\Scripts\python.exe" herramientas\generar_datos_demo.py --destino datos_demo
)

echo ============================================================
echo   ATRIO - MODO DEMOSTRACION (datos ficticios)
echo   Carpeta de datos: datos_demo
echo   No contiene informacion real del CECATI 31.
echo ============================================================
echo.
set "ATRIO_DATA_DIR=%CD%\datos_demo"
start "" http://localhost:8502
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8502 --server.address localhost
pause
