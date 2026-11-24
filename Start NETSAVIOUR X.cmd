@echo off
setlocal
cd /d "%~dp0"
where python.exe >nul 2>nul
if errorlevel 1 goto use_launcher
python.exe -c "import sys,struct;sys.exit(sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8)" >nul 2>nul
if errorlevel 1 goto use_launcher
python.exe launcher.py %*
goto finished
:use_launcher
py -3.12 launcher.py %*
:finished
set "NETSAVIOUR_EXIT=%ERRORLEVEL%"
if errorlevel 1 pause
exit /b %NETSAVIOUR_EXIT%
