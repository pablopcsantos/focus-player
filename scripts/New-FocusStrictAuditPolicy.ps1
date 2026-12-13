<#
.SYNOPSIS
  Gera proposta AppLocker RESTRITIVA, mas EXCLUSIVAMENTE EM AUDITORIA.
.DESCRIPTION
  Cria um XML que simula negar EXEs para uma conta local padrao de estudos,
  exceto executaveis explicitamente listados no modelo. TODOS os outros
  usuarios continuam com regra Allow *. NAO APLICA POLITICAS.
  Antes de qualquer futura ativacao: conta admin separada, recuperacao
  testada, auditoria prolongada e revisao do logon.
.EXAMPLE
  powershell -NoProfile -File .\Ferramentas\New-FocusStrictAuditPolicy.ps1 -FocusUser '.\FocusStudy' -PlayerDir 'C:\Program Files\FocusPlayer' -OutputPath '.\Focus-Strict-Audit.xml'
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$FocusUser,
  [Parameter(Mandatory=$true)][string]$PlayerDir,
  [string]$OutputPath='.\Focus-Strict-Audit.xml'
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT){
  throw 'Este gerador valida contas locais do Windows. Execute no Windows.'
}
$acct=New-Object Security.Principal.NTAccount($FocusUser)
$focusSid=$acct.Translate([Security.Principal.SecurityIdentifier]).Value
if($focusSid -notmatch '^S-1-5-21-'){
  throw 'A conta precisa ser uma conta de usuario local padrao.'
}
$users=@(Get-LocalUser -ErrorAction Stop)
if(-not ($users | Where-Object {$_.SID.Value -eq $focusSid})){
  throw 'A conta informada nao consta entre os usuarios locais.'
}
if($focusSid -eq [Security.Principal.WindowsIdentity]::GetCurrent().User.Value){
  throw 'Nao use a conta logada como conta de estudos; utilize uma conta dedicada.'
}
$admins=@(Get-LocalGroupMember -SID 'S-1-5-32-544' -ErrorAction Stop |
  ForEach-Object {$_.SID.Value})
if($focusSid -in $admins){throw 'A conta dedicada nao pode ser administradora.'}
$adminRecovery=@($users | Where-Object {$_.Enabled -and $_.SID.Value -in $admins -and $_.SID.Value -ne $focusSid})
if($adminRecovery.Count -eq 0){
  throw 'Nao foi identificada uma conta local administrativa habilitada para recuperacao.'
}

$dir=(Resolve-Path -LiteralPath $PlayerDir -ErrorAction Stop).ProviderPath
$dir=[IO.Path]::GetFullPath($dir).TrimEnd('\')
$programFiles=[IO.Path]::GetFullPath($env:ProgramFiles).TrimEnd('\')
if(-not $dir.StartsWith($programFiles+'\',[StringComparison]::OrdinalIgnoreCase)){
  throw 'Instale o player sob Program Files numa pasta nao gravavel pela conta de estudos.'
}
foreach($exe in @('FocusPlayer.exe','FocusPlayer-Foco.exe')){
  if(-not (Test-Path -LiteralPath (Join-Path $dir $exe) -PathType Leaf)){
    throw "Executavel ausente: $exe"
  }
}
$template=Join-Path $PSScriptRoot 'AppLocker-FocusAudit.template.xml'
if(-not (Test-Path -LiteralPath $template -PathType Leaf)){
  throw 'Modelo AppLocker nao encontrado junto do script.'
}
if(Test-Path -LiteralPath $OutputPath){throw 'Nao sobrescrevemos arquivos de politica. Escolha outro caminho.'}
$dest=[IO.Path]::GetFullPath($OutputPath)
if(-not (Test-Path -LiteralPath (Split-Path -Parent $dest) -PathType Container)){
  throw 'Diretorio de saida inexistente.'
}
[xml]$xml=Get-Content -LiteralPath $template -Raw
$collection=@($xml.AppLockerPolicy.RuleCollection | Where-Object {$_.Type -eq 'Exe'})
if($collection.Count -ne 1 -or $collection[0].EnforcementMode -ne 'AuditOnly'){
  throw 'Modelo invalido: a unica colecao deve ser EXE em AUDITORIA.'
}
$rules=@($collection[0].FilePathRule)
if($rules.Count -ne 2){throw 'Modelo invalido: esperadas duas regras.'}
$permit=@($rules | Where-Object {$_.Action -eq 'Allow'})
$deny=@($rules | Where-Object {$_.Action -eq 'Deny'})
if($permit.Count -ne 1 -or $deny.Count -ne 1 -or
   $permit[0].UserOrGroupSid -ne 'S-1-1-0' -or
   $permit[0].Conditions.FilePathCondition.Path -ne '*' -or
   $deny[0].Conditions.FilePathCondition.Path -ne '*'){
  throw 'Modelo nao preserva regra Allow geral e Deny isolada.'
}
$deny[0].SetAttribute('UserOrGroupSid',$focusSid)
$exceptions=@($deny[0].Exceptions.FilePathCondition)
foreach($exception in $exceptions){
  switch($exception.Path){
    '__PLAYER_EXE__' {$exception.SetAttribute('Path',(Join-Path $dir 'FocusPlayer.exe'))}
    '__FOCUS_EXE__' {$exception.SetAttribute('Path',(Join-Path $dir 'FocusPlayer-Foco.exe'))}
  }
}
if(@($deny[0].Exceptions.FilePathCondition | Where-Object {$_.Path -like '__*'}).Count -gt 0){
  throw 'Modelo contem excecoes nao substituidas.'
}
$xml.Save($dest)
Write-Output "Proposta SOMENTE AUDITORIA criada: $dest"
Write-Output "Conta afetada SE a politica fosse ativada: $FocusUser ($focusSid)"
Write-Warning 'Nenhuma politica foi aplicada, e nao ha bloqueio ativo.'
Write-Warning 'Explorer fica permitido para logon: nao impede por completo a abertura de pastas.'
Write-Warning 'AppLocker EXE nao cobre scripts, DLLs e apps empacotados. Tambem e preciso auditar acessibilidade.'
Write-Warning 'Nao aplique a politica em modo Enabled; apenas gere e simule nesta etapa.'
