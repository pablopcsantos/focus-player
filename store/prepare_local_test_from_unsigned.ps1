# Turn a downloaded UNSIGNED Partner Center MSIX into a separate locally
# signed package for testing on one Windows computer you control.
# Does NOT alter the original MSIX or import any certificate automatically.
# Requires Windows SDK x64 SignTool and Windows PowerShell 5.1+.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$UnsignedMsixPath
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if (-not (Test-Path -LiteralPath $UnsignedMsixPath -PathType Leaf)) {
    throw "MSIX file not found: $UnsignedMsixPath"
}
$source = (Resolve-Path -LiteralPath $UnsignedMsixPath).Path
if (-not $source.EndsWith(".msix", [StringComparison]::OrdinalIgnoreCase)) {
    throw "Expected a Microsoft Store .msix file"
}
if ($source.ToUpperInvariant().Contains("_LOCAL-TEST") -or $source.ToUpperInvariant().Contains("_TEST-ONLY")) {
    throw "Provide the ORIGINAL unsigned production MSIX, not a previously generated test file."
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::OpenRead($source)
try {
    if ($zip.GetEntry("AppxSignature.p7x") -ne $null) {
        throw "The input package is already signed. Do not overwrite an existing signature."
    }
    $entry = $zip.GetEntry("AppxManifest.xml")
    if ($entry -eq $null) { throw "AppxManifest.xml missing from the package." }
    $reader = New-Object System.IO.StreamReader($entry.Open())
    try { [xml]$manifest = $reader.ReadToEnd() }
    finally { $reader.Dispose() }
}
finally { $zip.Dispose() }

$name = [string]$manifest.Package.Identity.Name
$publisher = [string]$manifest.Package.Identity.Publisher
$version = [string]$manifest.Package.Identity.Version
if ($name -ne "pablopcdsantos.FocusPlayer" -or
    $publisher -ne "CN=A3E973B8-1411-4314-B754-F3DADD99C070") {
    throw "Wrong app identity: this tool can ONLY sign the official FocusPlayer MSIX."
}
if (-not $version) { throw "MSIX manifest version is missing." }
if ([string]$manifest.Package.Properties.DisplayName -cne "FocusPlayer" -or
    [string]$manifest.Package.Applications.Application.VisualElements.DisplayName -cne "FocusPlayer") {
    throw "MSIX display names must exactly match the reserved name: FocusPlayer."
}

$folder = Split-Path -Parent $source
$stem = [IO.Path]::GetFileNameWithoutExtension($source)
$output = Join-Path $folder ($stem + "_LOCAL-TEST.msix")
$public = Join-Path $folder "FocusPlayer-LOCAL-TEST-PUBLIC.cer"
if (Test-Path -LiteralPath $output) {
    throw "A local-test MSIX already exists at $output. Remove it manually before retrying."
}
if (Test-Path -LiteralPath $public) {
    throw "An earlier LOCAL-TEST certificate already exists. Move it to a backup folder before signing another test package."
}
Copy-Item -LiteralPath $source -Destination $output
try {
    & "$PSScriptRoot\sign_local_test.ps1" -PackagePath $output -Publisher $publisher -PublicCertificatePath $public
    if (-not (Test-Path -LiteralPath $public)) { throw "Public test certificate was not exported." }
    Write-Host ""
    Write-Host "Original unsigned package preserved: $source"
    Write-Host "Signed test package: $output"
    Write-Host "Public certificate: $public"
    Write-Host "SHA256: $((Get-FileHash -Algorithm SHA256 $output).Hash)"
    Write-Warning "Only on a PC you control: import the .cer into Cert:\LocalMachine\TrustedPeople, NOT TrustedRoot."
    Write-Host 'Administrator PowerShell command (run from the output folder):'
    Write-Host 'Import-Certificate -FilePath ".\FocusPlayer-LOCAL-TEST-PUBLIC.cer" -CertStoreLocation "Cert:\LocalMachine\TrustedPeople"'
    Write-Host "Then close elevated PowerShell and double-click the _LOCAL-TEST.msix."
}
catch {
    # The unsigned original remains untouched even if signing failed.
    if (Test-Path -LiteralPath $output) { Remove-Item -LiteralPath $output -Force }
    if (Test-Path -LiteralPath $public) { Remove-Item -LiteralPath $public -Force }
    throw
}
