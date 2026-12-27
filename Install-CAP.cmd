@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul || (
  echo Install Python 3.12 from python.org with the Python launcher and Tcl/Tk, then reopen this installer.
  pause
  exit /b 1
)
set "CAP_HOME=%LOCALAPPDATA%\CAP"
py -3.12 -m venv "%CAP_HOME%\venv" || goto fail
"%CAP_HOME%\venv\Scripts\python.exe" -m pip install . || goto fail
"%CAP_HOME%\venv\Scripts\python.exe" -m cap.models
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'CAP.lnk')); $s.TargetPath=(Join-Path $env:CAP_HOME 'venv\Scripts\pythonw.exe'); $s.Arguments='-m cap'; $s.WorkingDirectory=$env:CAP_HOME; $s.Save()" || goto fail
start "" "%CAP_HOME%\venv\Scripts\pythonw.exe" -m cap
exit /b 0
:fail
echo CAP installation failed. Check the message above and your Python 3.12 installation.
pause
exit /b 1
