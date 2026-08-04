@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "INSTALL_DIR=%~dp0"
set "CONFIG_FILE=%INSTALL_DIR%config.env"

if not exist "%CONFIG_FILE%" (
  echo No existe "%CONFIG_FILE%".
  echo Copia config.example.env como config.env y configura la URL, clave e impresora.
  pause
  exit /b 1
)

for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%CONFIG_FILE%") do (
  if not "%%A"=="" set "%%A=%%B"
)

where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%INSTALL_DIR%agent.py"
  exit /b %errorlevel%
)

where python >nul 2>nul
if %errorlevel%==0 (
  python "%INSTALL_DIR%agent.py"
  exit /b %errorlevel%
)

echo No se encontro Python. Instala primero el instalador incluido en el ZIP.
pause
exit /b 1
