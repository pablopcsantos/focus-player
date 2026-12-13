@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Compilar Focus Player Modern para Windows
where py >nul 2>nul
if errorlevel 1 (
    echo Instale Python 3 x64 em python.org antes de compilar.
    pause
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt "pyinstaller>=6.10,<7"
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name FocusPlayer-Modern --icon modern\assets\focus-player.ico --add-data "modern\assets\focus-player.ico;modern\assets" focus_modern.py
if errorlevel 1 goto :fail
echo.
echo EXE compilado em dist\FocusPlayer-Modern.exe
echo Requer VLC 3.x x64 instalado.
pause
exit /b 0
:fail
echo Falha na compilacao.
pause
exit /b 1
