#Requires -RunAsAdministrator
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param(
  [Parameter(Mandatory)][string]$FocusUser,
  [Parameter(Mandatory)][string]$PlayerExe,
  [switch]$Enable
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if(-not [IO.Path]::IsPathRooted($PlayerExe) -or -not (Test-Path -LiteralPath $PlayerExe -PathType Leaf)){
  throw 'PlayerExe deve ser um executavel existente em caminho absoluto.'
}
if([IO.Path]::GetExtension($PlayerExe) -ine '.exe'){throw 'PlayerExe deve apontar para .exe'}
$os=Get-CimInstance Win32_OperatingSystem
if($os.ProductType -ne 1){throw 'Este assistente foi projetado para Windows cliente, nao Windows Server.'}
$edition=(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').EditionID
if($edition -notmatch '^(Enterprise|Education|IoTEnterprise)'){
  throw "Edicao '$edition' nao homologada para Shell Launcher. Nao alterei o shell."
}
$account=New-Object Security.Principal.NTAccount($FocusUser)
$sid=$account.Translate([Security.Principal.SecurityIdentifier]).Value
$mySid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
if($sid -eq $mySid){throw 'Use uma conta de foco separada da conta administrativa atual.'}
$adminSids=Get-LocalGroupMember -SID 'S-1-5-32-544' -ErrorAction Stop | ForEach-Object {$_.SID.Value}
if($sid -in $adminSids){throw 'A conta de foco nao pode ser administradora.'}
$feature=Get-WindowsOptionalFeature -Online -FeatureName Client-EmbeddedShellLauncher -ErrorAction Stop
if($feature.State -ne 'Enabled'){
  throw 'Shell Launcher nao esta habilitado. Um administrador deve habilitar Client-EmbeddedShellLauncher e reiniciar antes de continuar.'
}
$ns='root/standardcimv2/embedded'
$klass=Get-CimClass -Namespace $ns -ClassName WESL_UserSetting -ErrorAction Stop
$exe=(Resolve-Path -LiteralPath $PlayerExe).ProviderPath
# Escape the path as a single quoted Windows command-line argument.
$command='"'+$exe.Replace('"','')+'"'
Write-Host "Conta dedicada: $FocusUser ($sid)"
Write-Host "Shell: $command"
Write-Warning 'Esta configuracao nao bloqueia todos os recursos do Windows e nao substitui testes em maquina dedicada.'
if($PSCmdlet.ShouldProcess($FocusUser,'Definir shell dedicado para a conta de foco')){
  $result=Invoke-CimMethod -CimClass $klass -MethodName SetCustomShell -Arguments @{
    Sid=$sid;Shell=$command;CustomReturnCodes=@();CustomReturnCodesAction=@();DefaultAction=0
  }
  if($result.ReturnValue -ne 0){throw "SetCustomShell falhou: $($result.ReturnValue)"}
  if($Enable){
    $r=Invoke-CimMethod -CimClass $klass -MethodName SetEnabled -Arguments @{Enabled=$true}
    if($r.ReturnValue -ne 0){throw "SetEnabled falhou: $($r.ReturnValue)"}
  }else{
    Write-Warning 'Perfil configurado, mas Shell Launcher global nao foi ativado. Use -Enable apos validar a recuperacao.'
  }
}
