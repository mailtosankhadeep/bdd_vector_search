@echo off
echo.
echo ========================================
echo   Vector Search Application
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

REM Check if we're in the right directory
if not exist "vector_search_app.py" (
    echo Error: Please run this script from the project root directory
    echo The vector_search_app.py file should be in the current directory
    pause
    exit /b 1
)

echo Checking if Gradio is installed...
python -c "import gradio" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Gradio...
    pip install gradio
    if %errorlevel% neq 0 (
        echo Error: Failed to install Gradio
        pause
        exit /b 1
    )
)

echo.
echo Starting Vector Search Application...
echo Application will open in your browser automatically
echo Interface: http://localhost:7860
echo Press Ctrl+C to stop
echo.

REM Start the application
python vector_search_app.py

echo.
echo Application stopped
pause