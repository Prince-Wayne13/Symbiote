@echo off
rem Symbiote installer: creates a Desktop shortcut and a Start Menu entry. Double-click to run.
where python >nul 2>nul || (echo Python 3 is needed. Install it from python.org, tick "Add to PATH", then run this again. & pause & exit /b 1)
set "HERE=%~dp0"
for %%I in ("%HERE%..") do set "ROOT=%%~fI\"
python -m pip install --user -r "%ROOT%requirements.txt" || (echo Could not install the packages. Run: python -m pip install -r requirements.txt & pause)
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell);foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){$l=$s.CreateShortcut($d+'\Symbiote.lnk');$l.TargetPath='pythonw.exe';$l.Arguments='\"%ROOT%src\symbiote_watch.py\"';$l.WorkingDirectory='%ROOT%';$l.Description='Symbiote';$l.IconLocation='%ROOT%src\assets\symbiote.ico';$l.Save()}"
echo.
echo Done. Use the "Symbiote" shortcut on your Desktop. It opens in your browser.
echo Press "Add folder" there to pick any folder with the normal Windows dialog.
pause
