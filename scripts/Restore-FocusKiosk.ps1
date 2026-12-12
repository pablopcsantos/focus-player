#Requires -RunAsAdministrator
[CmdletBinding(SupportsShouldProcess=$true,ConfirmImpact='High')]
param([Parameter(Mandatory)][string]$FocusUser,[switch]$DisableShellLauncher)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$sid=(New-Object Security.Principal.NTAccount($FocusUser)).Translate([Security.Principal.SecurityIdentifier]).Value
$klass=Get-CimClass -Namespace 'root/standardcimv2/embedded' -ClassName WESL_UserSetting
if($PSCmdlet.ShouldProcess($FocusUser,'Restaurar shell padrao da conta dedicada')){
  $r=Invoke-CimMethod -CimClass $klass -MethodName RemoveCustomShell -Arguments @{Sid=$sid}
  if($r.ReturnValue -ne 0){throw "RemoveCustomShell falhou: $($r.ReturnValue)"}
  if($DisableShellLauncher){
    $r=Invoke-CimMethod -CimClass $klass -MethodName SetEnabled -Arguments @{Enabled=$false}
    if($r.ReturnValue -ne 0){throw "SetEnabled falhou: $($r.ReturnValue)"}
  }
  Write-Host 'Configuracao removida. Saia e entre novamente na conta para aplicar.'
}
