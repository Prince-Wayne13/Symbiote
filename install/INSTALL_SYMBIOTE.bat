@echo off
setlocal
title Symbiote installer
rem ONE-CLICK INSTALLER: double-click this file. Needs internet the first time.
rem Options (optional):  INSTALL_SYMBIOTE.bat --lite   (small/slow laptop)   --full   --no-autostart   --uninstall
cd /d "%~dp0.."
set "PY="
where python >nul 2>nul && python -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && py -3 -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY (
  echo Python 3.10+ not found. Installing Python 3.12 ^(about 25 MB^) ...
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
  for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
)
if not defined PY (
  echo.
  echo Could not install Python automatically. Install it from https://www.python.org/downloads/
  echo ^(tick "Add python.exe to PATH"^), then double-click this file again.
  pause & exit /b 1
)
echo Using: %PY%
%PY% "%~dp0install_symbiote.py" %*
if errorlevel 1 (echo. & echo Something went wrong - see the messages above. & pause & exit /b 1)
echo.
pause
