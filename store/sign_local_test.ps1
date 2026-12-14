# Signs only a local Windows MSIX test artifact using an ephemeral certificate.
# SECURITY: the PFX/private key must NEVER be an artifact. Only public .cer.
# The unsigned production package is NOT signed by this script.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$PackagePath,
    [Parameter(Mandatory = $true)][string]$Publisher,
    [Parameter(Mandatory = $true)][string]$PublicCertificatePath
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if (-not (Test-Path -LiteralPath $PackagePath -PathType Leaf)) {
    throw "MSIX test package does not exist: $PackagePath"
}
if (-not $PackagePath.EndsWith("_LOCAL-TEST.msix", [StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to sign any MSIX not explicitly named *_LOCAL-TEST.msix."
}
if ($Publisher -ne "CN=A3E973B8-1411-4314-B754-F3DADD99C070") {
    throw "Unexpected certificate subject. Check the Focus Player identity."
}
$sdk = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
$signTool = Get-ChildItem -LiteralPath $sdk -Recurse -Filter "signtool.exe" -File -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match '\\x64\\signtool\.exe$' } |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $signTool) { throw "Windows SDK SignTool x64 is unavailable." }

$bytes = New-Object 'byte[]' 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
$password = [Convert]::ToBase64String($bytes)
$securePassword = ConvertTo-SecureString -String $password -AsPlainText -Force
$pfx = Join-Path ([IO.Path]::GetTempPath()) ("FocusPlayer-local-test-" + [guid]::NewGuid().ToString("N") + ".pfx")
$certificate = $null
try {
    $certificate = New-SelfSignedCertificate -Type Custom -Subject $Publisher `
        -KeyUsage DigitalSignature -KeyAlgorithm RSA -KeyLength 3072 `
        -KeyExportPolicy Exportable -CertStoreLocation "Cert:\CurrentUser\My" `
        -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}") `
        -FriendlyName "Focus Player - LOCAL TEST ONLY" `
        -NotAfter (Get-Date).AddDays(30)
    if (-not $certificate) { throw "Failed to create local test certificate." }

    $publicFolder = Split-Path -Parent $PublicCertificatePath
    if ($publicFolder) { New-Item -ItemType Directory -Force -Path $publicFolder | Out-Null }
    Export-Certificate -Cert $certificate -FilePath $PublicCertificatePath -Force | Out-Null
    Export-PfxCertificate -Cert $certificate -FilePath $pfx -Password $securePassword -Force | Out-Null

    Write-Host "Signing MSIX for LOCAL TEST ONLY (the certificate expires in 30 days)..."
    & $signTool.FullName sign /fd SHA256 /f "$pfx" /p "$password" "$PackagePath"
    if ($LASTEXITCODE -ne 0) { throw "SignTool could not sign the MSIX." }

    $authenticode = Get-AuthenticodeSignature -FilePath $PackagePath
    if (-not $authenticode.SignerCertificate) { throw "Signed MSIX has no signer certificate." }
    if ($authenticode.SignerCertificate.Thumbprint -ne $certificate.Thumbprint) {
        throw "MSIX signer does not match the exported local test certificate."
    }
    $expectedPublisher = $certificate.Subject
    if ($expectedPublisher -ne $Publisher) {
        throw "Signing certificate subject does not exactly match the MSIX Publisher."
    }
    Write-Host "Local-test MSIX signed by thumbprint: $($certificate.Thumbprint)"
    Write-Host "Windows may report UntrustedRoot until the PUBLIC certificate is imported on the test PC."
}
finally {
    # Do not publish or retain the signing PFX or the password in artifacts.
    if (Test-Path -LiteralPath $pfx) {
        Remove-Item -LiteralPath $pfx -Force -ErrorAction SilentlyContinue
    }
    if ($certificate) {
        $storePath = "Cert:\CurrentUser\My\$($certificate.Thumbprint)"
        if (Test-Path -LiteralPath $storePath) {
            Remove-Item -LiteralPath $storePath -Force -ErrorAction SilentlyContinue
        }
    }
    $password = $null
}
