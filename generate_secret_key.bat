@echo off
echo ====================================
echo Flask Secret Key Generator
echo ====================================
echo.

D:\Users\YUAN8.DESKTOP-IV28SBT\anaconda3\python.exe -c "import secrets; print('Your new FLASK_SECRET_KEY:'); print(secrets.token_hex(32))"

echo.
echo Copy the key above and paste it into Dokploy environment variables
echo.
pause
