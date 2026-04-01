@echo off
REM ============================================
REM LinkedIn Auto-Post Batch Script
REM FTE Silver Tier
REM ============================================

echo ============================================================
echo LinkedIn Auto-Post - Silver Tier FTE
echo ============================================================
echo.

REM Set LinkedIn token (replace with your actual token)
set LINKEDIN_ACCESS_TOKEN=YOUR_TOKEN_HERE

REM Check if token is set
if "%LINKEDIN_ACCESS_TOKEN%"=="YOUR_TOKEN_HERE" (
    echo WARNING: LinkedIn token not set!
    echo.
    echo Please edit this file and set LINKEDIN_ACCESS_TOKEN
    echo Or set environment variable:
    echo   set LINKEDIN_ACCESS_TOKEN=your_token_here
    echo.
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Python not found in PATH!
    echo Please install Python or add it to PATH
    pause
    exit /b 1
)

REM Run auto-post script
echo Running LinkedIn auto-post...
echo.
python auto_linkedin_post.py --schedule

REM Log execution
echo.
echo Execution completed at %date% %time% >> Logs\linkedin_scheduler.log
echo LinkedIn post executed at %date% %time% >> Logs\linkedin_scheduler.log

echo.
echo ============================================================
echo Done! Check Logs\linkedin_scheduler.log for history
echo ============================================================
echo.
pause
