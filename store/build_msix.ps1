# Build a self-contained Microsoft Store MSIX candidate (NOT auto-submitted).
# Needs exact Partner Center identity and the pinned SHA-256 of the official VLC ZIP.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Need([string]$key) {
    $value = [Environment]::GetEnvironmentVariable($key)
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Missing $key. Copy the *FocusPlayer* product identity from Partner Center."
    }
    return $value.Trim()
}

# Production package identity is public metadata supplied by the app owner
# from Partner Center. It is versioned in store/identity.json to avoid relying
# on user-provided CI variables and accidentally reusing another product ID.
$smokeOnly = $env:FOCUS_STORE_SMOKE_ONLY -eq "1"
$localTest = $env:FOCUS_STORE_LOCAL_TEST_ONLY -eq "1"
if ($smokeOnly -and $localTest) {
    throw "Smoke-only and signed local-test modes are mutually exclusive."
}
if ($localTest) {
    Write-Warning "LOCAL TEST ONLY: the artifact must NOT be uploaded to Microsoft Store."
}
if ($smokeOnly) {
    $identityName = Need "FOCUS_STORE_IDENTITY_NAME"
    $publisher = Need "FOCUS_STORE_PUBLISHER"
    $publisherDisplay = Need "FOCUS_STORE_PUBLISHER_DISPLAY"
    $displayName = "FocusPlayer"
    if (-not $identityName.StartsWith("UnitTests.")) {
        throw "Smoke build must use UnitTests.* identity, never a real Partner Center identity."
    }
    Write-Warning "SMOKE BUILD ONLY: synthetic identity; NOT valid for Microsoft Store submission."
} else {
    $identityFile = Join-Path $PSScriptRoot "identity.json"
    if (-not (Test-Path $identityFile)) { throw "FocusPlayer Partner Center identity not found." }
    $storeIdentity = Get-Content -Raw -Encoding UTF8 $identityFile | ConvertFrom-Json
    $identityName = [string]$storeIdentity.package_identity_name
    $publisher = [string]$storeIdentity.package_identity_publisher
    $publisherDisplay = [string]$storeIdentity.publisher_display_name
    $displayName = [string]$storeIdentity.package_display_name
    if ($displayName -cne "FocusPlayer") { throw "package_display_name must exactly match the reserved name: FocusPlayer." }
    if ($identityName -ne "pablopcdsantos.FocusPlayer" -or $publisher -ne "CN=A3E973B8-1411-4314-B754-F3DADD99C070") {
        throw "Unexpected product identity; verify store/identity.json against Partner Center."
    }
    foreach ($pair in @(@("FOCUS_STORE_IDENTITY_NAME", $identityName),
                        @("FOCUS_STORE_PUBLISHER", $publisher),
                        @("FOCUS_STORE_PUBLISHER_DISPLAY", $publisherDisplay))) {
        $override = [Environment]::GetEnvironmentVariable($pair[0])
        if (-not [string]::IsNullOrWhiteSpace($override) -and $override.Trim() -ne $pair[1]) {
            throw "Conflicting $($pair[0]): environment does not match Partner Center identity."
        }
    }
}

# Reproducible VideoLAN VLC 3.0.24 x64 ZIP SHA-256, cross-checked against
# archived public mirrors. Never silently upgrade this runtime.
$vlcHash = "fcf30850371ad10c9373cc4f0f4501e7dee49e3e9ae9f20c72fb2661a1ca6323"
$version = [Environment]::GetEnvironmentVariable("FOCUS_STORE_VERSION")
if ([string]::IsNullOrWhiteSpace($version)) {
    $version = if ($smokeOnly) { "1.0.0.0" } else { [string]$storeIdentity.default_version }
}
Write-Host "Package identity: $identityName"
Write-Host "Publisher: $publisher"
Write-Host "Version: $version"
$vlcUrl = "https://download.videolan.org/pub/videolan/vlc/3.0.24/win64/vlc-3.0.24-win64.zip"
$stage = Join-Path (Get-Location).Path "dist\MSIX-staging"
$archive = Join-Path (Get-Location).Path "dist\vlc-3.0.24-win64.zip"
$storeOutput = Join-Path (Get-Location).Path "dist\Store"
New-Item -ItemType Directory -Force -Path $storeOutput | Out-Null

Write-Host "Building PySide6/Qt Windows 64-bit onedir app..."
python -m pip install --disable-pip-version-check -r modern/requirements.txt "pyinstaller>=6.10,<7"
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
python scripts/build_icon.py
if ($LASTEXITCODE -ne 0) { throw "ICO generation failed" }
python -m PyInstaller --noconfirm --clean --onedir --windowed --collect-submodules winrt --name FocusPlayer --icon "assets/focus-player.ico" --add-data "assets/focus-player.ico;modern/assets" focus_modern.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller onedir build failed" }
if (-not (Test-Path "dist/FocusPlayer/FocusPlayer.exe")) {
    throw "Missing dist/FocusPlayer/FocusPlayer.exe"
}

if ($env:FOCUS_VLC_ARCHIVE_PATH -and (Test-Path $env:FOCUS_VLC_ARCHIVE_PATH)) {
    $archive = (Resolve-Path $env:FOCUS_VLC_ARCHIVE_PATH).Path
    Write-Host "Using supplied local VideoLAN x64 ZIP"
} else {
    Write-Host "Downloading VideoLAN libVLC ZIP *for build*, not at user installation..."
    Invoke-WebRequest -Uri $vlcUrl -OutFile $archive -MaximumRedirection 6
}
$actualHash = (Get-FileHash -Algorithm SHA256 $archive).Hash.ToLowerInvariant()
if ($actualHash -ne $vlcHash.ToLowerInvariant()) {
    throw "VLC ZIP SHA256 mismatch: refusing to package unverified runtime."
}

# VLC's binary ZIP contains COPYING.txt (GPL), whereas libVLC is LGPL-2.1.
# Include a complete LGPL text from VideoLAN's source repository, verifying
# the independent checksum published by Buildroot for VLC 3.0.24.
$lgplUrl = "https://raw.githubusercontent.com/videolan/vlc-3.0/master/COPYING.LIB"
$lgplFile = Join-Path (Get-Location).Path "dist\COPYING.LIB"
Invoke-WebRequest -Uri $lgplUrl -OutFile $lgplFile
$licenseHash = (Get-FileHash -Algorithm SHA256 $lgplFile).Hash.ToLowerInvariant()
if ($licenseHash -ne "dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551") {
    throw "Unexpected VLC COPYING.LIB SHA256; refusing LGPL distribution."
}

Write-Host "Staging offline desktop MSIX..."
python -m store.prepare_msix --lgpl-license "$lgplFile" --exe-dir "dist/FocusPlayer" --vlc-zip "$archive" --vlc-sha256 "$vlcHash" --staging "$stage" --identity-name "$identityName" --publisher "$publisher" --publisher-display-name "$publisherDisplay" --version "$version" --display-name "$displayName"
if ($LASTEXITCODE -ne 0) { throw "MSIX staging failed" }

# Collect third-party notices and actual staged-file inventory.
python -m store.collect_licenses --staging "$stage" --out "dist/LicenseAudit"
if ($LASTEXITCODE -ne 0) { throw "Third-party inventory collection failed" }

# Validate that the bundled VLC DLLs can actually load in the Windows build
# environment, without any VLC installation and without touching user files.
$env:PYTHON_VLC_LIB_PATH = Join-Path $stage "VLC\libvlc.dll"
$env:PYTHON_VLC_MODULE_PATH = Join-Path $stage "VLC"
$env:VLC_PLUGIN_PATH = Join-Path $stage "VLC\plugins"
$env:PATH = (Join-Path $stage "VLC") + ";" + $env:PATH
python -c "import os, vlc; os.add_dll_directory(os.environ['PYTHON_VLC_MODULE_PATH']); x=vlc.Instance('--quiet'); assert x is not None, 'libVLC failed'; print('Bundled libVLC initialized:',vlc.libvlc_get_version()); x.release()"
if ($LASTEXITCODE -ne 0) { throw "Bundled libVLC runtime failed startup check" }

# The Windows SDK's MakeAppx.exe, not PyInstaller, is responsible for MSIX.
$sdk = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
$makeAppx = Get-ChildItem -Path $sdk -Recurse -Filter "makeappx.exe" -File -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match '\\x64\\makeappx\.exe$' } |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $makeAppx) {
    throw "Windows SDK makeappx.exe not found. Install Windows SDK x64 packaging tools."
}
$suffix = if ($smokeOnly) { "_TEST-ONLY" } elseif ($localTest) { "_LOCAL-TEST" } else { "" }
$dest = Join-Path $storeOutput ("{0}_{1}_x64{2}.msix" -f $identityName, $version, $suffix)
Write-Host "Packing MSIX with $($makeAppx.FullName)"
& $makeAppx.FullName pack /d "$stage" /p "$dest" /o
if ($LASTEXITCODE -ne 0) { throw "MakeAppx semantic packaging validation failed" }
python -m store.verify_msix --msix "$dest" --identity-name "$identityName" --publisher "$publisher" --version "$version" --display-name "$displayName" --publisher-display-name "$publisherDisplay"
if ($LASTEXITCODE -ne 0) { throw "MSIX validation failed" }

if ($localTest) {
    $publicCert = Join-Path $storeOutput "FocusPlayer-LOCAL-TEST-PUBLIC.cer"
    & "$PSScriptRoot\sign_local_test.ps1" -PackagePath "$dest" -Publisher "$publisher" -PublicCertificatePath "$publicCert"
    if (-not (Test-Path -LiteralPath $publicCert)) { throw "Missing PUBLIC test certificate." }
    # Validate signed output too, preserving the version/identity in Partner Center.
    python -m store.verify_msix --msix "$dest" --identity-name "$identityName" --publisher "$publisher" --version "$version" --display-name "$displayName" --publisher-display-name "$publisherDisplay"
    if ($LASTEXITCODE -ne 0) { throw "Signed MSIX validation failed" }
    @'
FocusPlayer — MSIX LOCAL TEST ONLY

This package is signed with a TEMPORARY self-signed developer certificate.
DO NOT upload this signed MSIX to Partner Center and DO NOT distribute it
to the public. Production Store submissions use the unsigned MSIX artifact.

Only on a computer you control, after confirming the files came from the
FocusPlayer GitHub Actions workflow:

1. Open Windows PowerShell as Administrator.
2. Navigate to the folder where the artifacts were extracted.
3. Import ONLY the PUBLIC .cer into TrustedPeople, NOT TrustedRoot:
   Import-Certificate -FilePath ".\FocusPlayer-LOCAL-TEST-PUBLIC.cer" -CertStoreLocation "Cert:\LocalMachine\TrustedPeople"
4. Close the elevated PowerShell.
5. Double-click the *_LOCAL-TEST.msix package and install it.

If the installation is still blocked, do not disable Windows signature
verification. Inspect the certificate and AppX deployment event logs.

AFTER TESTING:
  Open certlm.msc > Trusted People > Certificates and remove ONLY the
  certificate with the thumbprint in the certificate file, and uninstall
  FocusPlayer from Windows Settings > Apps > Installed apps.

The certificate expires after 30 days. A new test build may require trusting
a different public certificate. NEVER import the private PFX key.
'@ | Set-Content -LiteralPath (Join-Path $storeOutput "LEIA-ME-TESTE-LOCAL.txt") -Encoding UTF8
}

$hash = (Get-FileHash -Algorithm SHA256 $dest).Hash.ToLowerInvariant()
"$hash  $([IO.Path]::GetFileName($dest))" | Set-Content -Encoding ASCII (Join-Path $storeOutput "SHA256SUMS.txt")
if ($localTest) {
    Write-Host "SIGNED LOCAL TEST MSIX: $dest"
    Write-Host "PUBLIC TEST CERTIFICATE: $publicCert"
    Write-Host "Read LEIA-ME-TESTE-LOCAL.txt before importing the certificate."
} else {
    Write-Host "Unsigned Store MSIX candidate: $dest"
    Write-Host "Do NOT sideload unsigned MSIX. Microsoft Store will sign upon successful certification."
}
