@echo off
rem Runs Symbiote and starts it again if it stops by itself. Ctrl+C stops it for good.
python "%~dp0..\tools\keep_running.py" %*
