@echo off
title DONG UNG DUNG HWOOD SEO AI
cd /d "%~dp0"

echo Dang tat ung dung HWOOD SEO AI va toan bo 5 Bot...
python -c "import os; from modules.app_lifecycle import stop_entire_app; stop_entire_app(os.getcwd(), close_browser=True)" >nul 2>&1
if %errorlevel% neq 0 (
    py -3 -c "import os; from modules.app_lifecycle import stop_entire_app; stop_entire_app(os.getcwd(), close_browser=True)" >nul 2>&1
)
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and ( ($_.Name -in @('python.exe','pythonw.exe') -and ($_.CommandLine -like '*streamlit*' -or $_.CommandLine -like '*run_bot_farm.py*' -or $_.CommandLine -like '*app_launcher.pyw*')) -or ($_.Name -in @('chrome.exe','msedge.exe') -and ($_.CommandLine -like '*.app_profile*' -or $_.CommandLine -like '*bot_profiles*')) ) } | ForEach-Object { taskkill /F /T /PID $_.ProcessId | Out-Null }"
echo.
echo [OK] Da dong tat ca tien trinh ung dung HWOOD SEO AI va 5 Bot thanh cong.
timeout /t 2 >nul
