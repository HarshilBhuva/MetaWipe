@echo off
echo ========================================
echo   Metadata Wipe - Setup Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.13 or higher from python.org
    pause
    exit /b 1
)

echo [INFO] Python detected:
python --version
echo.

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not installed or not in PATH
    pause
    exit /b 1
)

echo [INFO] Installing dependencies...
echo This may take a few minutes, please wait...
echo.

pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install dependencies
    echo Please check the error messages above
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Setup Complete!
echo ========================================
echo.
echo You can now run the application using:
echo   - Double-click "run.bat"
echo   - Or run: python app.py
echo.
pause
