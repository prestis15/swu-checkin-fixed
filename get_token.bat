@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY (
  where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [错误] 没有找到 Python，请先安装 Python 3.8+ 并勾选 Add python.exe to PATH。
  pause
  exit /b 1
)

%PY% -c "import requests, websocket" >nul 2>nul
if errorlevel 1 (
  echo [提示] 缺少依赖，正在安装 requests / websocket-client ...
  %PY% -m pip install requests websocket-client
  if errorlevel 1 (
    echo [错误] 依赖安装失败，请手动运行：%PY% -m pip install requests websocket-client
    pause
    exit /b 1
  )
)

%PY% get_token_from_browser.py %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
