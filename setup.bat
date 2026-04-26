@echo off

echo Setting up Stock Dashboard...
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python not found
    pause
    exit /b 1
)

echo Python found
echo.

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Installing packages...
python -m pip install --upgrade pip -q
pip install -r requirements.txt -q

echo.
echo Verifying...
python -c "import fastapi, pandas, yfinance" 2>nul

if %errorlevel% equ 0 (
    echo.
    echo Setup complete!
    echo.
    echo Run: python app.py
    echo Open: http://localhost:8000
) else (
    echo Error: Installation failed
    pause
    exit /b 1
)

pause
