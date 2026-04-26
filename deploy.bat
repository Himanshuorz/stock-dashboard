@echo off
echo Stock Dashboard Deployment Script
echo ==================================

echo Step 1: Checking GitHub CLI...
gh --version >nul 2>&1
if %errorlevel% neq 0 (
    echo GitHub CLI not found. Please install it first:
    echo winget install --id GitHub.cli
    pause
    exit /b 1
)

echo GitHub CLI found!

echo.
echo Step 2: Please authenticate with GitHub...
gh auth login

echo.
echo Step 3: Creating GitHub repository...
gh repo create stock-dashboard --public --source=. --push --description "NSE Stock Market Dashboard with FastAPI"

if %errorlevel% equ 0 (
    echo.
    echo Repository created successfully!
    echo.
    echo Now go to https://render.com and:
    echo 1. Connect your GitHub account
    echo 2. Create new Web Service
    echo 3. Select stock-dashboard repository
    echo 4. Use these settings:
    echo    - Runtime: Python 3
    echo    - Build Command: pip install -r requirements.txt
    echo    - Start Command: uvicorn app:app --host 0.0.0.0 --port $PORT
    echo.
    echo Your app will be live at: https://stock-dashboard.onrender.com
) else (
    echo Failed to create repository
)

pause