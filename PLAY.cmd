@echo off
rem Launcher for Arkanoid: double-click this file.
rem All real work is done by play.ps1 (Java check, first-run engine download, build, run).
rem NOTE: this file must stay ASCII-only with CRLF line endings: cmd.exe misreads UTF-8
rem Cyrillic and cannot execute a .cmd file that has LF-only line endings.
rem NOTE: on failure we must exit with a non-zero code, and "pause" must not swallow it,
rem so the error path ends with an explicit "exit /b 1".
cd /d "%~dp0"

where pwsh >nul 2>nul
if %errorlevel%==0 (
  pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0play.ps1" %*
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0play.ps1" %*
)

if not errorlevel 1 exit /b 0

echo.
echo Game failed to start. See details above. Manual: README.md, section "Quick start".
pause
exit /b 1
