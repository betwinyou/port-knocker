@echo off
echo ====================================
echo Port Knocker Local Test
echo ====================================
echo.

REM 设置环境变量
set FLASK_SECRET_KEY=local-test-secret-key
set ADMIN_USER=admin
set ADMIN_PASS=password123

REM 尝试找到 Python
set PYTHON_CMD=
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    for /f "tokens=*" %%i in ('where python ^| findstr /v "WindowsApps"') do (
        set PYTHON_CMD=%%i
        goto :found
    )
)

REM 尝试 Anaconda 路径
if exist "D:\Users\YUAN8.DESKTOP-IV28SBT\anaconda3\python.exe" (
    set PYTHON_CMD=D:\Users\YUAN8.DESKTOP-IV28SBT\anaconda3\python.exe
    goto :found
)

echo 错误: 找不到 Python!
echo 请安装 Python 3.7+ 或确保 Anaconda已安装
pause
exit /b 1

:found
echo 找到 Python: %PYTHON_CMD%
echo.

echo Installing Flask...
"%PYTHON_CMD%" -m pip install Flask

echo.
echo Starting Flask application...
echo Login: http://localhost:5000
echo Username: admin
echo Password: password123
echo.
echo Press Ctrl+C to stop
echo.

"%PYTHON_CMD%" app.py
pause
