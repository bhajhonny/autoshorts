@echo off
REM ==== EDIT THESE TWO LINES: paste your free keys between the = and the end of the line (no spaces, no quotes) ====
set GROQ_API_KEY=
set GEMINI_API_KEY=
REM Video language: en = English, hi = Hindi
set LANGUAGE=hi
REM ================================================================================================================
cd /d "%~dp0"
py -3.12 pipeline\make_local.py %1
echo.
echo Finished. Your video is in the "videos" folder.
pause
