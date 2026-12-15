# Optional WACK attempt on a disposable Windows CI runner.
param([Parameter(Mandatory=$true)][string]$PackagePath,
      [Parameter(Mandatory=$true)][string]$CertificatePath,
      [string]$OutputDir = "dist/WACK")
$ErrorActionPreference = "Stop"
$OutputDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir)
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
$status = [ordered]@{ status = "NOT_RUN"; package_sha256 = $null; sdk_tool = $null; reset_exit_code = $null; test_exit_code = $null; message = "" }
$trusted = $null
$added = $false
try {
    $package = (Resolve-Path -LiteralPath $PackagePath).Path
    if ($package -notmatch '_LOCAL-TEST\.msix$') { throw "Use signed LOCAL-TEST only." }
    $status.package_sha256 = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash.ToLowerInvariant()
    $certFile = (Resolve-Path -LiteralPath $CertificatePath).Path
    $cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new($certFile)
    if ($cert.Subject -ne "CN=A3E973B8-1411-4314-B754-F3DADD99C070") { throw "Wrong publisher certificate" }
    $kit = Join-Path ([Environment]::GetEnvironmentVariable("ProgramFiles(x86)")) "Windows Kits\10\App Certification Kit\appcert.exe"
    if (-not (Test-Path -LiteralPath $kit)) { throw "WACK not installed in this environment." }
    $status.sdk_tool = (Get-Item -LiteralPath $kit).VersionInfo.FileVersion
    if ([Diagnostics.Process]::GetCurrentProcess().SessionId -eq 0) { throw "WACK requires an active user session, not Session 0." }
    $trusted = "Cert:\LocalMachine\TrustedPeople\$($cert.Thumbprint)"
    if (-not (Test-Path -LiteralPath $trusted)) {
        Import-Certificate -FilePath $certFile -CertStoreLocation "Cert:\LocalMachine\TrustedPeople" | Out-Null
        $added = $true
    }
    $status.status = "ATTEMPTED"
    & $kit reset
    $status.reset_exit_code = $LASTEXITCODE
    if ($LASTEXITCODE -ne 0) { throw "WACK reset failed." }
    & $kit test -appxpackagepath "$package" -reportoutputpath (Join-Path $OutputDir "WACK.xml")
    $status.test_exit_code = $LASTEXITCODE
    if (Test-Path -LiteralPath (Join-Path $OutputDir "WACK.xml")) {
        $status.status = "REPORT_GENERATED_REVIEW_REQUIRED"
        $status.message = "Review XML/HTML and applicable tests; exit code alone is not certification."
    } else { throw "WACK did not produce XML; no validation result." }
} catch {
    $status.message = $_.Exception.Message
    if ($status.status -eq "ATTEMPTED") { $status.status = "INCOMPLETE" }
    Write-Warning $status.message
} finally {
    if ($added -and $trusted -and (Test-Path -LiteralPath $trusted)) {
        Remove-Item -LiteralPath $trusted -Force
    }
    $status | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $OutputDir "status.json") -Encoding UTF8
}
Write-Host ($status | ConvertTo-Json)
