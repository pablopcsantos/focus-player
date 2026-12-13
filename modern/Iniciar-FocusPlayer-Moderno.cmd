@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Focus Player Modern - Preparacao
echo.
echo  Focus Player Modern - Interface grafite
echo  Esta versao e uma previa Qt. Nao modifica o FocusPlayer.exe legado.
echo.
where py >nul 2>nul
if errorlevel 1 (
    echo Python 3 nao encontrado. Instale Python 3.11 ou superior em python.org.
    pause
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    echo Criando ambiente isolado na pasta .venv...
    py -3 -m venv ".venv"
    if errorlevel 1 goto :fail
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r "requirements.txt"
    if errorlevel 1 goto :fail
)
echo Iniciando Focus Player Modern...
".venv\Scripts\python.exe" -m modern.app
if errorlevel 1 goto :fail
exit /b 0
:fail
echo.
echo O Focus Player Modern encontrou um erro.
echo Confira se Python x64, VLC 3.x x64 e as dependencias estao instalados.
pause
exit /b 1
