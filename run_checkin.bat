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

%PY% -c "import requests" >nul 2>nul
if errorlevel 1 (
  echo [提示] 缺少 requests，正在安装 ...
  %PY% -m pip install requests
  if errorlevel 1 (
    echo [错误] 安装失败，请手动运行：%PY% -m pip install requests
    pause
    exit /b 1
  )
)

if not exist ".token_cache" if "%SWU_TOKEN%"=="" (
  echo [提示] 还没有 token。先扫码获取一次，之后每天可直接双击本文件。
  echo.
  choice /c YN /m "现在运行 get_token.bat 扫码获取吗"
  if errorlevel 2 exit /b 1
  call "%~dp0get_token.bat" --no-checkin
  if not exist ".token_cache" (
    echo [错误] 仍然没有拿到 token，请重试。
    pause
    exit /b 1
  )
)

%PY% check_in.py
set "RC=%ERRORLEVEL%"
echo.
echo 退出码: %RC%  ^(0/1/2/5 正常，3 密码错误，4 网络错误，6 token 失效，7 接口异常^)
pause
exit /b %RC%
