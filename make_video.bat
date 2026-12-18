@echo off
REM ==== EDIT THESE TWO LINES: paste your free keys after the = (no spaces, no quotes) ====
REM Leave a line empty if you do not have that key. Do NOT commit real keys to GitHub.
set GROQ_API_KEY=
set GEMINI_API_KEY=
REM Style: 2d = flat cartoon (new), 3d = old blocky
set STYLE=2d
REM Video language: en = English, hi = Hindi
set LANGUAGE=hi
REM To use YOUR OWN script, write it in my_script.txt and remove REM from the next line:
REM set MY_SCRIPT=my_script.txt
REM ================================================================================================================
cd /d "%~dp0"
py -3.12 pipeline\make_local.py %1
echo.
echo Finished. Your video is in the "videos" folder.
pause
