@echo off
setlocal
chcp 65001 >nul
set "SCRIPT=%~dp0Ferramentas\Diagnostico-ControleApps.ps1"
set "REPORT=%TEMP%\FocusPlayer-Diagnostico.txt"
if not exist "%SCRIPT%" (
  echo Arquivo de diagnostico nao encontrado: %SCRIPT%
  pause
  exit /b 1
)
echo Focus Player - Diagnostico de compatibilidade Windows Home
echo Apenas leitura. Nao altera usuarios, politicas ou servicos.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" > "%REPORT%" 2>&1
if errorlevel 1 (
  echo O diagnostico encontrou um erro. Veja o resultado abaixo:
) else (
  echo Diagnostico concluido.
)
echo.
type "%REPORT%"
echo.
echo Resultado salvo em: "%REPORT%"
echo Este arquivo pode conter detalhes do sistema. Revise antes de compartilhar.
pause
