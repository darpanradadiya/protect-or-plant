@echo off
rem Protect or Plant: start the dashboard on Windows. Double-click this file.
rem The first run needs internet: it sets up the Python packages in .venv_app (a few minutes).
rem After that the dashboard also runs offline. Without internet the map turns plain (no streets).
rem Works in the project folder and in the sponsor package (where the project sits in .\code).
setlocal
cd /d "%~dp0"
if exist "code\app\app.py" cd code
if not exist "app\app.py" (
  echo Cannot find app\app.py next to this file.
  pause
  exit /b 1
)

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto :nopython
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto :nopython

if not exist ".venv_app\installed.txt" (
  echo First run: setting up the dashboard in .venv_app. This needs internet and takes a few minutes.
  %PY% -m venv .venv_app
  if errorlevel 1 goto :fail
  ".venv_app\Scripts\python.exe" -m pip install --disable-pip-version-check -r app\requirements.txt
  if errorlevel 1 goto :fail
  echo ok> ".venv_app\installed.txt"
)

echo.
echo Starting the dashboard at http://localhost:8501
echo Your browser opens in a few seconds. Close this window to stop the dashboard.
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 8; Start-Process 'http://localhost:8501'"
".venv_app\Scripts\python.exe" -m streamlit run app\app.py --server.port 8501
pause
exit /b 0

:nopython
echo Python 3.11 or newer is needed. Get it from https://www.python.org/downloads/
echo During setup, tick "Add python.exe to PATH". Then run this file again.
pause
exit /b 1

:fail
echo Setup failed. Check the internet connection and run this file again.
pause
exit /b 1
