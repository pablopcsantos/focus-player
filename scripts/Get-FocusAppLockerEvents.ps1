<#
.SYNOPSIS
  Lê eventos AppLocker sem alterar políticas ou serviços.
.DESCRIPTION
  Exibe eventos permitidos (8002), hipoteticamente bloqueados (8003)
  e bloqueados (8004). Nenhum dado é transmitido pela ferramenta.
#>
[CmdletBinding()]
param(
    [ValidateRange(1,168)][int]$Hours=24,
    [ValidateRange(10,2000)][int]$MaxEvents=300,
    [string]$ExportCsv=''
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$log='Microsoft-Windows-AppLocker/EXE and DLL'
$filter=@{
    LogName=$log
    Id=@(8001,8002,8003,8004,8008)
    StartTime=(Get-Date).AddHours(-$Hours)
}
try {
    $events=@(Get-WinEvent -FilterHashtable $filter -MaxEvents $MaxEvents -ErrorAction Stop)
}catch{
    Write-Warning "Sem eventos disponíveis ($log). Talvez o AppLocker nunca tenha sido ativado em auditoria; nada foi modificado."
    return
}
$items=@($events | ForEach-Object {
    $msg=if($_.Message){($_.Message -replace '[\r\n]+',' ').Trim()}else{''}
    [pscustomobject]@{
        Time=$_.TimeCreated
        EventId=$_.Id
        Meaning=switch($_.Id){
            8001 {'Politica aplicada'} 8002 {'Permitido'}
            8003 {'Permitido, mas seria BLOQUEADO em Enforcement'}
            8004 {'BLOQUEADO efetivamente'}
            8008 {'Componente indisponivel na edicao'}
            default {'Outro'}
        }
        Text=$msg
    }
})
$items | Select-Object Time,EventId,Meaning,
    @{Name='MessageExcerpt';Expression={if($_.Text.Length -gt 160){$_.Text.Substring(0,160)}else{$_.Text}}} |
    Format-Table -AutoSize -Wrap | Out-String | Write-Output
if($ExportCsv){
    $dest=[IO.Path]::GetFullPath($ExportCsv)
    if(Test-Path -LiteralPath $dest){throw 'Arquivo de exportação já existe: não sobrescrever.'}
    $items | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath $dest
    Write-Output "Dados locais gravados em: $dest"
    Write-Warning 'O CSV pode conter caminhos de arquivos e nomes de contas; não o publique sem revisar.'
}
Write-Warning 'A presença de eventos 8003 demonstra apenas auditoria, NÃO imposição de bloqueio.'
