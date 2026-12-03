@echo off
chcp 65001 >nul
title ATRIO - En ejecucion
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] ATRIO no esta instalado. Ejecuta primero INSTALAR_ATRIO.bat
  pause
  exit /b 1
)

echo ============================================================
echo   Iniciando ATRIO ...
echo   Se abrira tu navegador en http://localhost:8501
echo   Para detener ATRIO, cierra esta ventana.
echo ============================================================
echo.

start "" http://localhost:8501
".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8501 --server.address localhost

echo.
echo ATRIO se detuvo.
pause
