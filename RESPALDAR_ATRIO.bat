@echo off
chcp 65001 >nul
title ATRIO - Respaldo
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] ATRIO no esta instalado.
  pause
  exit /b 1
)

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set "DT=%%I"
set "SELLO=%DT:~0,4%-%DT:~4,2%-%DT:~6,2%_%DT:~8,2%-%DT:~10,2%"
if not exist "respaldos" mkdir "respaldos"

echo Creando respaldo en respaldos\ATRIO_RESPALDO_%SELLO%.zip ...
".venv\Scripts\python.exe" -c "import centro,sys; open(r'respaldos\ATRIO_RESPALDO_%SELLO%.zip','wb').write(centro.backup()); print('Respaldo creado correctamente.')"
echo.
echo Listo. Copia ese archivo ZIP a una USB o nube institucional.
pause
