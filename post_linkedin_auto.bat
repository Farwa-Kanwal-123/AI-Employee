 1 @echo off
      2 echo ============================================================
      3 echo LinkedIn Auto-Post - Scheduled Task
      4 echo ============================================================
      5 echo.
      6 
      7 cd /d D:\Quarter_4\hackathone-0-FTE\silver_tier
      8 
      9 REM Run auto-post with schedule mode (no confirmation)
     10 python auto_linkedin_post.py --schedule
     11 
     12 echo.
     13 echo Execution completed at %date% %time% >> Logs\linkedin_scheduler.log
     14 echo LinkedIn post executed at %date% %time% >> Logs\linkedin_scheduler.log