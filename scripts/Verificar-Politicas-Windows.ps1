<#
.SYNOPSIS
  Verifica recursos de AppLocker/App Control no Windows sem alterar o sistema.
.DESCRIPTION
  SOMENTE LEITURA. CiTool e usado APENAS com -lp -json.
  Nunca instala/remove politicas, altera contas ou inicia servicos.
#>
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$service=Get-Service -Name AppIDSvc -ErrorAction SilentlyContinue
$cmdlets=@('Get-AppLockerPolicy','Set-AppLockerPolicy','New-AppLockerPolicy','Test-AppLockerPolicy')
$available=@{}
foreach($cmdlet in $cmdlets){
    $available[$cmdlet]=[bool](Get-Command -Name $cmdlet -ErrorAction SilentlyContinue)
}
$cspState='Indeterminado'
try{
    $cls=Get-CimClass -Namespace 'root/cimv2/mdm/dmmap' -ClassName 'MDM_AppLocker_ApplicationLaunchRestrictions01' -ErrorAction Stop
    if($cls){$cspState='Classe de consulta encontrada, nao prova suporte a deploy'}
}catch{
    $cspState='Nao disponivel/sem acesso nesta conta'
}
$ciInfo=[ordered]@{Tool='Ausente';PolicyCount=$null;SystemManagedCount=$null;OtherCount=$null}
$tool=Join-Path $env:windir 'System32\CiTool.exe'
if(Test-Path -LiteralPath $tool -PathType Leaf){
    $ciInfo.Tool='Presente'
    try{
        $jsonLines=@(& $tool -lp -json 2>$null)
        if($LASTEXITCODE -ne 0){throw "CiTool retornou $LASTEXITCODE"}
        $data=($jsonLines -join [Environment]::NewLine)|ConvertFrom-Json -ErrorAction Stop
        if($null -eq $data.Policies){throw 'CiTool nao apresentou a lista Policies'}
        $policies=@($data.Policies)
        $ciInfo.PolicyCount=$policies.Count
        $ciInfo.SystemManagedCount=@($policies|Where-Object {$_.IsSystemPolicy -eq $true}).Count
        $ciInfo.OtherCount=$policies.Count-$ciInfo.SystemManagedCount
    }catch{
        $ciInfo.Tool="Presente, mas falha de consulta: $($_.Exception.Message)"
    }
}
[ordered]@{
    Notice='SOMENTE LEITURA, nenhuma politica instalada ou alterada.'
    AppIdentity=[ordered]@{
        Exists=[bool]$service
        Status=if($service){[string]$service.Status}else{'Nao encontrado'}
        StartType=if($service){[string]$service.StartType}else{'Nao encontrado'}
    }
    AppLockerManagementCmdlets=$available
    AppLockerCspClass=$cspState
    AppControlCiTool=$ciInfo
    Interpretation='CiTool e ferramenta de politicas globais de App Control, NAO e um editor AppLocker por usuario. Politica App Control global nao deve ser aplicada para restricao temporaria de video.'
    Docs='https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/citool-commands'
} | ConvertTo-Json -Depth 6
