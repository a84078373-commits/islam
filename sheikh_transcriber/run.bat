@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Installing/updating packages if needed...
python -m pip install -r requirements.txt
echo.
python main.py
echo.
pause
