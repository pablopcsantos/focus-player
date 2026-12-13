<#
.SYNOPSIS
  Diagnóstico SOMENTE LEITURA da disponibilidade de controle de aplicativos
  no Windows 11 Home. Nunca habilita, modifica ou implanta políticas.
.EXAMPLE
  powershell -NoProfile -File .\scripts\Diagnostico-ControleApps.ps1
#>
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'

$nt=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$service=Get-Service -Name 'AppIDSvc' -ErrorAction SilentlyContinue
$cmdlets=[ordered]@{}
foreach($name in @('Get-AppLockerPolicy','Set-AppLockerPolicy','New-AppLockerPolicy','Get-CIPolicy','ConvertFrom-CIPolicy','CiTool.exe','Test-AppLockerPolicy','Get-AppLockerFileInformation')){
  $c=Get-Command -Name $name -ErrorAction SilentlyContinue
  $cmdlets[$name]=[bool]$c
}
$logs=[ordered]@{}
foreach($name in @('Microsoft-Windows-AppLocker/EXE and DLL','Microsoft-Windows-AppLocker/MSI and Script')){
  try {
    $log=Get-WinEvent -ListLog $name -ErrorAction Stop
    $logs[$name]=[ordered]@{Available=$true;IsEnabled=[bool]$log.IsEnabled}
  }catch{
    $logs[$name]=[ordered]@{Available=$false;IsEnabled=$false}
  }
}
$report=[ordered]@{
  Warning='SOMENTE LEITURA. Nenhuma politica foi instalada ou habilitada.'
  Edition=$nt.EditionID
  DisplayVersion=$nt.DisplayVersion
  Build=$nt.CurrentBuild
  AppIdentityService=[ordered]@{
    Exists=[bool]$service
    Status=if($service){[string]$service.Status}else{'NotFound'}
    StartType=if($service){[string]$service.StartType}else{'Unknown'}
  }
  AvailableTools=$cmdlets
  EventLogs=$logs
  Reference='https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/applocker/requirements-to-use-applocker'
  Next='Verificar possibilidade de regras por usuario em conta PADRAO dedicada, primeiro em AUDITORIA, com administrador de recuperacao.'
}
$report|ConvertTo-Json -Depth 5
