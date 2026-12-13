@echo off
rem Windows launcher that does not depend on the PowerShell execution policy.
setlocal
cd /d "%~dp0"

set "PYTHON=.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Creating virtual environment in .venv ...
    python -m venv .venv
    if errorlevel 1 goto :setup_error
    "%PYTHON%" -m pip install --upgrade pip
    if errorlevel 1 goto :setup_error
)

echo Installing/updating dependencies ...
"%PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :setup_error

echo.
echo Starting on http://127.0.0.1:8000  (Ctrl+C to stop)
echo.
"%PYTHON%" -m backend.app --host 127.0.0.1 --port 8000 %*
exit /b 0

:setup_error
echo.
echo Setup failed. Check that Python 3.11 or newer is installed and on PATH.
echo Try running: python --version
pause
exit /b 1
