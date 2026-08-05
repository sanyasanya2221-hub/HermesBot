@echo off
title Instagram Automation Pro
color 0A

echo ========================================
echo   Instagram Automation Pro
echo ========================================
echo.

:: Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Ошибка: Python не установлен!
    pause
    exit /b 1
)

:: =========================================================
:: 1. Проверяем, запущен ли Chrome с отладкой
:: =========================================================
echo [1/3] Проверка Chrome...

python -c "import socket; s=socket.socket(); s.settimeout(1); result=s.connect_ex(('127.0.0.1',9222)); exit(0 if result==0 else 1)" 2>nul
if errorlevel 1 (
    echo Chrome с отладкой не найден, запускаю...
    
    :: Проверяем пути к Chrome
    if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
        set "CHROME_PATH=C:\Program Files\Google\Chrome\Application\chrome.exe"
    ) else if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
        set "CHROME_PATH=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ) else if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
        set "CHROME_PATH=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
    ) else (
        echo ❌ Chrome не найден! Установите Chrome
        pause
        exit /b 1
    )
    
    :: ✅ ИСПРАВЛЕНО: правильно заключаем путь в кавычки
    start "" "%CHROME_PATH%" --remote-debugging-port=9222 --user-data-dir="%USERPROFILE%\AppData\Local\Google\Chrome\User Data"
    echo ✅ Chrome запущен
    timeout /t 5 /nobreak >nul
) else (
    echo ✅ Chrome с отладкой уже запущен
)
echo.

:: =========================================================
:: 2. Запуск автоматизации
:: =========================================================
echo [2/3] Запуск Instagram Automation...
echo.
echo ========================================
echo  Программа подключится к Chrome
echo  Не закрывайте Chrome вручную!
echo ========================================
echo.

python gui_modern.py

echo.
echo ========================================
echo  Работа завершена
echo ========================================
pause