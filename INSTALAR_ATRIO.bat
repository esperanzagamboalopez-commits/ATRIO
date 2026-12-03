@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title ATRIO - Instalacion
cd /d "%~dp0"

echo ============================================================
echo   ATRIO - Instalacion para Windows
echo   Jefatura de Capacitacion - CECATI No. 31
echo ============================================================
echo.

REM --- 1. Localizar Python ---
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
  where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo [ERROR] No se encontro Python en este equipo.
  echo.
  echo   Instala Python 3.12 desde: https://www.python.org/downloads/windows/
  echo   IMPORTANTE: marca la casilla "Add python.exe to PATH" durante la instalacion.
  echo   Despues vuelve a ejecutar este archivo.
  echo.
  pause
  exit /b 1
)
echo [OK] Python encontrado: %PY%
%PY% --version

REM --- 2. Crear entorno virtual ---
if not exist ".venv\Scripts\python.exe" (
  echo.
  echo [1/3] Creando entorno virtual .venv ...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo [ERROR] No se pudo crear el entorno virtual.
    pause
    exit /b 1
  )
) else (
  echo [1/3] El entorno virtual ya existe.
)

REM --- 3. Instalar dependencias ---
echo.
echo [2/3] Instalando dependencias (puede tardar unos minutos) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo [ERROR] Fallo la instalacion de dependencias.
  echo Revisa tu conexion a internet e intenta de nuevo.
  pause
  exit /b 1
)

REM --- 4. Configurar contrasena local ---
echo.
echo [3/3] Configuracion de acceso
if not exist ".streamlit" mkdir ".streamlit"
if exist ".streamlit\secrets.toml" (
  echo Ya existe una contrasena configurada en .streamlit\secrets.toml
) else (
  echo Define la contrasena con la que entraras a ATRIO.
  set /p CLAVE=Contrasena nueva: 
  if "!CLAVE!"=="" (
    echo [AVISO] No escribiste contrasena. Se usara "atrio" solo para pruebas.
    set "CLAVE=atrio"
  )
  > ".streamlit\secrets.toml" echo ATRIO_PASSWORD = "!CLAVE!"
  echo [OK] Contrasena guardada en .streamlit\secrets.toml
)

echo.
echo ============================================================
echo   Instalacion terminada.
echo   Abre ATRIO con: INICIAR_ATRIO.bat
echo ============================================================
pause
