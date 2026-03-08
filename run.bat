@echo off
REM FriendShare Production Run Script for Windows
REM Usage: run.bat [start|stop|restart|status]

setlocal enabledelayedexpansion

REM Configuration
set APP_NAME=friendshare
set APP_DIR=%~dp0
set VENV_DIR=%APP_DIR%venv
set PID_FILE=%APP_DIR%%APP_NAME%.pid
set LOG_FILE=%APP_DIR%%APP_NAME%.log
set ERROR_LOG=%APP_DIR%%APP_NAME%.error.log
set HOST=%HOST:~0,0%0.0.0.0%
set PORT=%PORT:~0,0%5000%
set WORKERS=%WORKERS:~0,0%4%

REM Colors (Windows 10+)
for /F "tokens=1,2 delims=#" %%a in ('"prompt #$H#$E# & echo on & for %%b in (1) do rem"') do (
  set "DEL=%%a"
  set "COLOR_GREEN=%%b[32m"
  set "COLOR_YELLOW=%%b[33m"
  set "COLOR_RED=%%b[31m"
  set "COLOR_RESET=%%b[0m"
)

REM Functions
:log_info
echo %COLOR_GREEN%[INFO]%COLOR_RESET% %1
goto :eof

:log_warn
echo %COLOR_YELLOW%[WARN]%COLOR_RESET% %1
goto :eof

:log_error
echo %COLOR_RED%[ERROR]%COLOR_RESET% %1
goto :eof

:check_python
where python >nul 2>&1
if %errorlevel% neq 0 (
    :log_error "Python not found. Please install Python 3.11+"
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
:log_info "Using Python: !PYTHON_VERSION!"
goto :eof

:setup_venv
if not exist "%VENV_DIR%" (
    :log_info "Creating virtual environment..."
    python -m venv "%VENV_DIR%"
)
:log_info "Virtual environment created"
goto :eof

:activate_venv
call "%VENV_DIR%\Scripts\activate.bat"
:log_info "Virtual environment activated"
goto :eof

:install_deps
:log_info "Installing dependencies..."
python -m pip install --upgrade pip
pip install -r "%APP_DIR%requirements.txt"
:log_info "Dependencies installed"
goto :eof

:check_env
if not exist "%APP_DIR%.env" (
    :log_warn ".env file not found. Copying from .env.example..."
    copy "%APP_DIR%.env.example" "%APP_DIR%.env"
    :log_warn "Please edit .env file with your configuration"
)
goto :eof

:start
if exist "%PID_FILE%" (
    :log_warn "Application may already be running. Check task manager."
    tasklist /FI "WINDOWTITLE eq friendshare*" /NH 2>nul | find "python" >nul
    if %errorlevel% equ 0 (
        :log_warn "FriendShare is already running"
        goto :eof
    )
)

:log_info "Starting FriendShare..."
:log_info "Host: %HOST%, Port: %PORT%, Workers: %WORKERS%"

REM Create upload directory
if not exist "%APP_DIR%static\uploads" mkdir "%APP_DIR%static\uploads"

REM Start gunicorn (using waitress for Windows)
cd /d "%APP_DIR%"
start "friendshare" /B python -m waitress --listen=%HOST%:%PORT% --threads=%WORKERS% app:app

:log_info "FriendShare started"
:log_info "Access the application at http://localhost:%PORT%"
goto :eof

:stop
:log_info "Stopping FriendShare..."
taskkill /FI "WINDOWTITLE eq friendshare*" /IM python.exe /T /F 2>nul
if exist "%PID_FILE%" del "%PID_FILE%"
:log_info "FriendShare stopped"
goto :eof

:restart
call :stop
timeout /t 2 /nobreak >nul
call :start
goto :eof

:status
tasklist /FI "WINDOWTITLE eq friendshare*" /NH 2>nul | find "python" >nul
if %errorlevel% equ 0 (
    :log_info "FriendShare is running"
) else (
    :log_warn "FriendShare is not running"
)
goto :eof

:setup
:log_info "Setting up FriendShare..."
call :check_python
call :setup_venv
call :activate_venv
call :install_deps
call :check_env
:log_info "Setup complete!"
:log_warn "Edit .env file with your configuration before starting"
goto :eof

REM Main
if "%1"=="" goto :help
if /i "%1"=="start" (
    call :check_env
    call :start
    goto :eof
)
if /i "%1"=="stop" (
    call :stop
    goto :eof
)
if /i "%1"=="restart" (
    call :restart
    goto :eof
)
if /i "%1"=="status" (
    call :status
    goto :eof
)
if /i "%1"=="setup" (
    call :setup
    goto :eof
)

:help
echo Usage: %0 [start^|stop^|restart^|status^|setup]
echo.
echo Commands:
echo   setup   - Install dependencies and create virtual environment
echo   start   - Start the application
echo   stop    - Stop the application
echo   restart - Restart the application
echo   status  - Check application status
echo.
echo Environment variables:
echo   HOST     - Server host (default: 0.0.0.0)
echo   PORT     - Server port (default: 5000)
echo   WORKERS  - Number of workers (default: 4)
goto :eof
