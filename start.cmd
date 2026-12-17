@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
if exist "D:\python\python.exe" set "PY=D:\python\python.exe"
if not defined PY (
  where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [错误] 未找到 Python 3。请确认 D:\python\python.exe 存在，或已安装 Python 3 并加入 PATH。
  pause
  exit /b 1
)

%PY% -X utf8 "server\app.py" --open
if errorlevel 1 (
  echo.
  echo 服务异常退出，请查看上方错误信息。
  pause
)
