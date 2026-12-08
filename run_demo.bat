@echo off
echo ========================================================
echo   PondSense - One-Command Live Aquaculture Demo Launcher
echo ========================================================
cd /d "%~dp0"
python scripts\demo_runner.py %*
pause
