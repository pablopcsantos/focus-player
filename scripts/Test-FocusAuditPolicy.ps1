<#
.SYNOPSIS
  Testa OFFLINE uma política AppLocker candidata contra executáveis comuns.
.DESCRIPTION
  O teste não aplica políticas e não altera serviços.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$FocusUser,
  [Parameter(Mandatory=$true)][string]$XmlPath,
  [Parameter(Mandatory=$true)][string]$PlayerDir
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if(-not (Get-Command 'Test-AppLockerPolicy' -ErrorAction SilentlyContinue)){
  throw 'Test-AppLockerPolicy não disponível. Nenhuma alteração foi feita.'
}
$source=(Resolve-Path -LiteralPath $XmlPath).ProviderPath
[xml]$policy=Get-Content -LiteralPath $source -Raw
$exe=@($policy.AppLockerPolicy.RuleCollection | Where-Object {$_.Type -eq 'Exe'})
if($exe.Count -ne 1 -or $exe[0].EnforcementMode -ne 'AuditOnly'){
  throw 'Só analisamos candidatos EXE com EnforcementMode=AuditOnly.'
}
$player=(Resolve-Path -LiteralPath $PlayerDir).ProviderPath
$targets=[ordered]@{
  'Focus Player'=(Join-Path $player 'FocusPlayer.exe')
  'Focus launcher'=(Join-Path $player 'FocusPlayer-Foco.exe')
  'Explorer'=(Join-Path $env:windir 'explorer.exe')
  'Prompt de comando'=(Join-Path $env:windir 'System32\cmd.exe')
  'PowerShell'=(Join-Path $env:windir 'System32\WindowsPowerShell\v1.0\powershell.exe')
  'Notepad'=(Join-Path $env:windir 'System32\notepad.exe')
}
$edgeItem=Get-Item -LiteralPath 'Env:ProgramFiles(x86)' -ErrorAction SilentlyContinue
$edgeDir=if($null -ne $edgeItem){$edgeItem.Value}else{$env:ProgramFiles}
if($edgeDir){
  $edge=Join-Path $edgeDir 'Microsoft\Edge\Application\msedge.exe'
  if(Test-Path -LiteralPath $edge -PathType Leaf){$targets['Microsoft Edge']=$edge}
}
$results=@()
foreach($name in $targets.Keys){
  $path=$targets[$name]
  if(-not (Test-Path -LiteralPath $path -PathType Leaf)){continue}
  try{
    $decisions=@(Test-AppLockerPolicy -XMLPolicy $source -Path $path -User $FocusUser -ErrorAction Stop)
    foreach($decision in $decisions){
      $results += [pscustomobject]@{
        Program=$name;Path=$path;Decision=[string]$decision.PolicyDecision
      }
    }
  }catch{
    $results += [pscustomobject]@{Program=$name;Path=$path;Decision="ERROR: $($_.Exception.Message)"}
  }
}
$results | Format-Table -AutoSize | Out-String | Write-Output
Write-Warning 'SIMULACAO OFFLINE: nenhuma politica aplicada; o bloqueio real no Windows Home ainda requer teste.'
Write-Warning 'Explorer permitido na proposta atual para preservar login; esta nao e a politica final.'
