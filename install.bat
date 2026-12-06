@echo off
rem Symbiote installer: creates a Desktop shortcut and a Start Menu entry. Double-click to run.
where python >nul 2>nul || (echo Python 3 is needed. Install it from python.org, tick "Add to PATH", then run this again. & pause & exit /b 1)
set "HERE=%~dp0"
python -c "import numpy" 2>nul || python -m pip install --user -r "%~dp0requirements.txt" || echo Could not install numpy. Run: python -m pip install numpy
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell);foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){$l=$s.CreateShortcut($d+'\Symbiote.lnk');$l.TargetPath='pythonw.exe';$l.Arguments='\"%HERE%symbiote_watch.py\"';$l.WorkingDirectory='%HERE%';$l.Description='Symbiote';$l.IconLocation='%HERE%assets\symbiote.ico';$l.Save()}"
echo.
echo Done. Use the "Symbiote" shortcut on your Desktop. It opens in your browser.
echo Press "Add folder" there to pick any folder with the normal Windows dialog.
pause
