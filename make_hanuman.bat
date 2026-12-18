@echo off
REM ==== EDIT THESE LINES: paste your keys after the = (no spaces, no quotes) ====
REM Two accounts per AI? Fill the _2 lines too - the studio rotates between them and runs scenes in parallel.
REM Leave a line empty if you do not have that key. Do NOT commit real keys to GitHub.
set XAI_API_KEY=
set XAI_API_KEY_2=
set GEMINI_API_KEY=
set GEMINI_API_KEY_2=
REM ================================================================================================================
cd /d "%~dp0"
if "%~1"=="" (
  echo Starting the Hanuman Studio web page at http://127.0.0.1:8787
  start "" http://127.0.0.1:8787
  py -3.12 -m hanuman web
) else (
  py -3.12 -m hanuman %*
)
pause
