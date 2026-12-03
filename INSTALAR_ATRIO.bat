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
  echo (La contrasena no puede quedar vacia. Evita los caracteres ! y ^,
  echo  que el instalador puede interpretar mal.)
  call :PEDIR_CLAVE
  if errorlevel 1 exit /b 1
  > ".streamlit\secrets.toml" echo ATRIO_PASSWORD = "!CLAVE!"
  echo [OK] Contrasena guardada en .streamlit\secrets.toml
)

echo.
echo ============================================================
echo   Instalacion terminada.
echo   Abre ATRIO con: INICIAR_ATRIO.bat
echo ============================================================
pause
exit /b 0

REM --- Subrutina: pedir una contrasena no vacia (maximo 3 intentos) ---
REM Paso 0 (seguridad): antes, si no se escribia nada, la instalacion
REM ponia la contrasena por defecto "atrio" y cualquiera podia entrar.
REM Ahora la instalacion se cancela si no se escribe una contrasena.
:PEDIR_CLAVE
set "INTENTOS=0"
:REPETIR_CLAVE
set "CLAVE="
set /p CLAVE=Contrasena nueva: 
if not "!CLAVE!"=="" exit /b 0
set /a INTENTOS+=1
echo [ERROR] La contrasena no puede estar vacia. Intento !INTENTOS! de 3.
if !INTENTOS! GEQ 3 (
  echo No se configuro ninguna contrasena. Vuelve a ejecutar la instalacion.
  pause
  exit /b 1
)
goto REPETIR_CLAVE
