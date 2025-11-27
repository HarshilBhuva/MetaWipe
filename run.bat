@echo off
echo ========================================
echo   Metadata Wipe - Starting Server
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please run setup.bat first
    pause
    exit /b 1
)

REM Check if dependencies are installed
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Dependencies not installed
    echo Please run setup.bat first to install dependencies
    pause
    exit /b 1
)

echo [INFO] Starting Metadata Wipe server...
echo.
echo The application will open at: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start the Flask application
python app.py

REM If the server stops
echo.
echo Server stopped.
pause
