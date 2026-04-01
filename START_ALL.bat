@echo off
echo ============================================================
echo FTE Silver Tier - Master Server
echo ============================================================
echo.
echo Starting all services...
echo - Gmail Watcher
echo - WhatsApp Watcher
echo - Approval Handler
echo - Process Needs Action (every 30 min)
echo - LinkedIn Scheduler (Mon/Wed/Fri 10 AM)
echo - Status Monitor (every 5 min)
echo.
echo Press Ctrl+C to stop all services
echo ============================================================
echo.

cd /d D:\Quarter_4\hackathone-0-FTE\silver_tier
python server.py

pause
