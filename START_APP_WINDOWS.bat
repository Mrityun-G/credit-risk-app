@echo off
title Credit risk app
cd /d "%~dp0"

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY goto nopython

%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))"
if errorlevel 1 goto oldpython

if not exist ".venv\Scripts\python.exe" (
    echo Creating a private Python folder for the app...
    %PY% -m venv .venv
    if errorlevel 1 goto failed
)

if not exist ".venv\installed.txt" (
    echo Installing. The first time takes a few minutes. Keep this window open...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
    echo done> ".venv\installed.txt"
)

echo.
echo Starting. The app opens in your browser at http://localhost:8501
echo Keep this window open while you use the app. Close it to stop.
echo.
".venv\Scripts\python.exe" -m streamlit run streamlit_app.py --server.address localhost --browser.gatherUsageStats false
if errorlevel 1 goto failed
goto end

:nopython
echo Python was not found. Install it from https://www.python.org/downloads/
echo On the first screen, tick "Add python.exe to PATH". Then double-click this file again.
goto end

:oldpython
echo Your Python is too old. Install version 3.10 or newer from https://www.python.org/downloads/
goto end

:failed
echo.
echo Something went wrong. Take a screenshot of this window.

:end
pause
