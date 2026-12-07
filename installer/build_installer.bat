@echo off
rem Double-click to build the Symbiote setup. The result opens in installer\dist\<version>\
cd /d "%~dp0.."
python installer\build_installer.py %*
if errorlevel 1 (echo. & echo Build failed - see above. & pause & exit /b 1)
pause
