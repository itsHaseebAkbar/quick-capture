@echo off
setlocal
set "APP_ROOT=%~dp0"
if exist "%APP_ROOT%runtime\python\pythonw.exe" (
  start "" "%APP_ROOT%runtime\python\pythonw.exe" -E -s -B "%APP_ROOT%app.pyw" %*
  exit /b
)
where pyw.exe >nul 2>&1
if errorlevel 1 (
  echo Quick Capture needs Python 3.13 with Tk enabled, or its bundled local runtime.
  pause
  exit /b 1
)
start "" pyw.exe -3.13 -E -s -B "%APP_ROOT%app.pyw" %*
