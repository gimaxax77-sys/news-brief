@echo off
REM News brief every 2 hours: collect -> render -> publish to GitHub Pages.
REM Called by Windows Task Scheduler via _TOOLS\run-hidden\newsbrief.vbs. Keep this file CRLF + ASCII only:
REM   LF breaks cmd parsing, and Korean text here corrupts the shared log.
cd /d "D:\.CODE\AXdata\axdata_15_news_brief"
set PYTHONIOENCODING=utf-8
set LOG=D:\.CODE\AXdata\axdata_15_news_brief\brief_log.txt
set PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe

"%PY%" -X utf8 -u brief.py >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [%date% %time%] collect failed, not publishing >> "%LOG%"
  exit /b 1
)

REM Commit only when the page actually changed, to avoid empty commits.
git diff --quiet -- docs/index.html
if errorlevel 1 (
  git add docs/index.html >> "%LOG%" 2>&1
  git commit -q -m "chore: refresh news brief" >> "%LOG%" 2>&1
  git push -q origin main >> "%LOG%" 2>&1
  echo [%date% %time%] published >> "%LOG%"
) else (
  echo [%date% %time%] no change, skipped publish >> "%LOG%"
)

REM Send the news alert only after the live page shows this run (waits up to 5 min, then sends anyway).
"%PY%" -X utf8 -u brief.py --after-publish >> "%LOG%" 2>&1
