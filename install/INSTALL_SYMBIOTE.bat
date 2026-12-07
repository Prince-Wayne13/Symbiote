@echo off
setlocal EnableExtensions
title Symbiote installer
rem ONE-CLICK INSTALLER: double-click this file. Needs internet the first time.
rem Uses any Python 3.11 or newer already on this PC. If none is found, installs Python for you (no admin rights needed).
rem Options (optional):  INSTALL_SYMBIOTE.bat --lite   (small/slow laptop)   --full   --no-autostart   --uninstall
cd /d "%~dp0.." || (echo Could not open the Symbiote folder.& pause & exit /b 1)

set "PYVER=3.12.10"
set "TMPF=%TEMP%\symbiote_pycheck.txt"
set "PY="

call :find
if defined PY goto :found

echo Python 3.11 or newer was not found on this computer.
echo Installing Python %PYVER% for your user only. About 25 MB, no admin rights needed ...
call :download_install
call :find
if defined PY goto :found

echo Direct download did not work. Trying Windows Package Manager ...
call :winget_install
call :find
if defined PY goto :found

echo.
echo Could not install Python automatically.
echo Install Python 3.11 or newer from https://www.python.org/downloads/
echo ^(tick "Add python.exe to PATH"^), then double-click this file again.
pause
exit /b 1

:found
del "%TMPF%" >nul 2>nul
echo Using: %PY%
"%PY%" "%~dp0install_symbiote.py" %*
if errorlevel 1 (
  echo.
  echo Something went wrong - see the messages above.
  pause
  exit /b 1
)
echo.
pause
exit /b 0

:find
set "PY="
call :try python
call :try py -3
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do call :try "%%~D\python.exe"
for /d %%D in ("%ProgramFiles%\Python3*") do call :try "%%~D\python.exe"
exit /b 0

:try
if defined PY exit /b 0
set "CAND="
del "%TMPF%" >nul 2>nul
"%~1" %~2 -c "import sys;print(sys.executable if sys.version_info>=(3,11) else '')" >"%TMPF%" 2>nul
if exist "%TMPF%" set /p CAND=<"%TMPF%"
if defined CAND if exist "%CAND%" set "PY=%CAND%"
exit /b 0

:download_install
set "SUFFIX=-amd64"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "SUFFIX=-arm64"
if /i "%PROCESSOR_ARCHITEW6432%"=="ARM64" set "SUFFIX=-arm64"
if /i "%PROCESSOR_ARCHITECTURE%"=="x86" if not defined PROCESSOR_ARCHITEW6432 set "SUFFIX="
set "URL=https://www.python.org/ftp/python/%PYVER%/python-%PYVER%%SUFFIX%.exe"
set "INST=%TEMP%\python-%PYVER%-setup.exe"
del "%INST%" >nul 2>nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue';[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;try{Invoke-WebRequest -UseBasicParsing -Uri '%URL%' -OutFile '%INST%'}catch{exit 1};$s=Get-AuthenticodeSignature '%INST%';if($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notlike '*Python Software Foundation*'){exit 2}"
if errorlevel 1 (
  del "%INST%" >nul 2>nul
  exit /b 1
)
start "" /wait "%INST%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0 Include_test=0 Include_doc=0 Shortcuts=0
del "%INST%" >nul 2>nul
exit /b 0

:winget_install
where winget >nul 2>nul || exit /b 1
winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
exit /b 0
