@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo  قبل التشغيل: اغلق Google Chrome بالكامل
echo  (Task Manager ^> انهِ كل عمليات chrome.exe)
echo ============================================
echo.
pause

echo جاري التفريغ...
python transcribe_one.py "ذاكر نايك" "https://youtu.be/b-myaOM51JY"
echo.
pause
