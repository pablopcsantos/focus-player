<#
.SYNOPSIS
  Gera uma PROPOSTA AppLocker em modo AUDITORIA para uma conta de estudos.
.DESCRIPTION
  NUNCA instala ou habilita políticas. O arquivo é para análise e testes
  offline; não use Set-AppLockerPolicy nesta etapa.
.EXAMPLE
  powershell -NoProfile -File .\scripts\New-FocusAuditPolicy.ps1 -FocusUser '.\FocusStudy' -PlayerDir 'C:\FocusPlayer' -OutputPath '.\Focus-Audit.xml'
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$FocusUser,
  [Parameter(Mandatory=$true)][string]$PlayerDir,
  [string]$OutputPath='.\Focus-AppLocker-AUDIT-ONLY.xml'
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'

if(-not [Environment]::OSVersion.Platform.Equals([PlatformID]::Win32NT)){
  throw 'Execute este gerador apenas no Windows.'
}
$focusSid=(New-Object Security.Principal.NTAccount($FocusUser)).Translate([Security.Principal.SecurityIdentifier]).Value
if($focusSid -eq [Security.Principal.WindowsIdentity]::GetCurrent().User.Value){
  throw 'Não use a mesma conta de foco e a conta atual.'
}
$admins=@(Get-LocalGroupMember -SID 'S-1-5-32-544' -ErrorAction Stop | ForEach-Object {$_.SID.Value})
if($focusSid -in $admins){throw 'A conta de foco deve ser padrão (não administradora).'}
$dir=(Resolve-Path -LiteralPath $PlayerDir -ErrorAction Stop).ProviderPath.TrimEnd('\')
foreach($exe in @('FocusPlayer.exe','FocusPlayer-Foco.exe')){
  if(-not (Test-Path -LiteralPath (Join-Path $dir $exe) -PathType Leaf)){
    throw "Executável ausente: $exe em $dir"
  }
}
if($dir -match '^(?i)C:\\Users\\' -or $dir -match '^(?i)[A-Z]:\\Temp'){
  throw 'Instale os executáveis em uma pasta fixa, protegida contra escrita pela conta de foco (ex.: C:\Program Files\FocusPlayer).'
}
$folder=Split-Path -Parent ([IO.Path]::GetFullPath($OutputPath))
if(-not (Test-Path -LiteralPath $folder -PathType Container)){throw "Diretório de saída inexistente: $folder"}
if(Test-Path -LiteralPath $OutputPath){throw 'O arquivo de saída já existe. Use outro caminho para não sobrescrever políticas.'}

$xml=New-Object System.Xml.XmlDocument
$xml.AppendChild($xml.CreateXmlDeclaration('1.0','utf-8',$null)) | Out-Null
$policy=$xml.CreateElement('AppLockerPolicy');$policy.SetAttribute('Version','1')
$xml.AppendChild($policy)|Out-Null
$collection=$xml.CreateElement('RuleCollection');$collection.SetAttribute('Type','Exe')
$collection.SetAttribute('EnforcementMode','AuditOnly')
$policy.AppendChild($collection)|Out-Null

function Add-PathRule([string]$sid,[string]$name,[string]$path){
  $rule=$xml.CreateElement('FilePathRule')
  $rule.SetAttribute('Id',[guid]::NewGuid().ToString())
  $rule.SetAttribute('Name',$name)
  $rule.SetAttribute('Description','CANDIDATO - SOMENTE AUDITORIA - nao instalar')
  $rule.SetAttribute('UserOrGroupSid',$sid)
  $rule.SetAttribute('Action','Allow')
  $conditions=$xml.CreateElement('Conditions')
  $cond=$xml.CreateElement('FilePathCondition');$cond.SetAttribute('Path',$path)
  $conditions.AppendChild($cond)|Out-Null
  $rule.AppendChild($conditions)|Out-Null
  $collection.AppendChild($rule)|Out-Null
}
# Manter contas de recuperação e contas de sistema sem restrições na proposta.
foreach($sid in @('S-1-5-18','S-1-5-19','S-1-5-20','S-1-5-32-544')){
  Add-PathRule $sid "Conta de servico/administradores $sid" '*'
}
try{
  foreach($local in Get-LocalUser -ErrorAction Stop){
    $sid=$local.SID.Value
    if($sid -ne $focusSid -and $sid -notin $admins -and $sid -notin @('S-1-5-18','S-1-5-19','S-1-5-20')){
      Add-PathRule $sid "Outra conta local $($local.Name)" '*'
    }
  }
}catch{
  throw 'Não foi possível listar outras contas locais. Recusando gerar uma política que possa bloquear usuários não identificados.'
}

Add-PathRule $focusSid 'Focus Player' (Join-Path $dir 'FocusPlayer.exe')
Add-PathRule $focusSid 'Focus Player - launcher' (Join-Path $dir 'FocusPlayer-Foco.exe')
# Lista ilustrativa. Ainda requer testes reais de login, shell, aplicativos
# de acessibilidade, codecs e programas essenciais no modo de auditoria.
foreach($required in @(
  '%WINDIR%\explorer.exe',
  '%WINDIR%\System32\userinit.exe',
  '%WINDIR%\System32\dwm.exe',
  '%WINDIR%\System32\ctfmon.exe',
  '%WINDIR%\System32\conhost.exe',
  '%WINDIR%\System32\sihost.exe',
  '%WINDIR%\System32\RuntimeBroker.exe',
  '%WINDIR%\System32\taskhostw.exe',
  '%WINDIR%\System32\backgroundTaskHost.exe'
)){
  Add-PathRule $focusSid "Requer validar: $required" $required
}
$xml.Save([IO.Path]::GetFullPath($OutputPath))
Write-Output "Proposta gravada em: $([IO.Path]::GetFullPath($OutputPath))"
Write-Warning 'ESTE XML NÃO FOI APLICADO. Modo AUDIT ONLY; NÃO transforma a sessão em quiosque.'
Write-Warning 'Explorer permitido para login: o arquivo ainda não pode impedir acesso a pastas!'
Write-Warning 'Demais contas de domínio/MSA e políticas existentes precisam de auditoria. Não execute Set-AppLockerPolicy automaticamente.'
