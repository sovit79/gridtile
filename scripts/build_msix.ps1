# Builds GridTile_1.2.0_x64.msix from the PyInstaller onedir output.
#
#   powershell -File scripts\build_msix.ps1            # unsigned -> upload to Partner Center
#   powershell -File scripts\build_msix.ps1 -SelfSign  # test-signed -> local install test
#
# The Store re-signs uploaded packages, so the unsigned .msix is the artifact
# you submit. -SelfSign creates a throwaway CN=GridTile certificate, trusts it
# for the current user and signs a second package so you can
# Add-AppxPackage it locally before paying for anything.

param(
    [switch]$SelfSign,
    [string]$Version = "1.3.6.0"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root "dist\GridTile"
$stage = Join-Path $root "build\msix"
$out = Join-Path $root "build\GridTile_$($Version.Substring(0, $Version.LastIndexOf('.'))).x64.msix"

if (-not (Test-Path (Join-Path $dist "GridTile.exe"))) {
    Write-Error "dist\GridTile\GridTile.exe missing - run: python scripts\build_exe.py"
}

# --- locate the Windows SDK tools ------------------------------------------
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10\bin"
$makeappx = Get-ChildItem $sdkRoot -Recurse -Filter makeappx.exe |
    Where-Object { $_.FullName -match "x64" } | Sort-Object FullName -Descending |
    Select-Object -First 1 -ExpandProperty FullName
if (-not $makeappx) { Write-Error "makeappx.exe not found under $sdkRoot" }
Write-Host "makeappx: $makeappx"

# --- staging layout: AppxManifest.xml + content\ + images\ ------------------
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path "$stage\images" -Force | Out-Null
Copy-Item (Join-Path $root "installer\AppxManifest.xml") "$stage\AppxManifest.xml"
Copy-Item $dist "$stage\content\GridTile" -Recurse
if (-not (Test-Path (Join-Path $root "assets\gridtile-310x150.png"))) {
    python (Join-Path $root "scripts\make_icon.py")
}
Copy-Item (Join-Path $root "assets\gridtile-44.png")      "$stage\images\Square44x44Logo.png"
Copy-Item (Join-Path $root "assets\gridtile-150.png")     "$stage\images\Square150x150Logo.png"
Copy-Item (Join-Path $root "assets\gridtile-310.png")     "$stage\images\Square310x310Logo.png"
Copy-Item (Join-Path $root "assets\gridtile-310x150.png") "$stage\images\Wide310x150Logo.png"
Copy-Item (Join-Path $root "assets\gridtile-50.png")      "$stage\images\storelogo.png"

# --- pack -------------------------------------------------------------------
if (Test-Path $out) { Remove-Item $out -Force }
& $makeappx pack /d $stage /p $out /o | Select-Object -Last 2
Write-Host "packed: $out  size: $((Get-Item $out).Length)"

# --- optional self-signing (local test only) --------------------------------
if ($SelfSign) {
    [xml]$manifestXml = Get-Content (Join-Path $root "installer\AppxManifest.xml")
    $publisher = $manifestXml.Package.Identity.Publisher
    if (-not $publisher) { $publisher = "CN=GridTile" }
    $cert = Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -eq $publisher } | Select-Object -First 1
    if (-not $cert) {
        $cert = New-SelfSignedCertificate -Type Custom -Subject $publisher `
            -KeyUsage DigitalSignature -FriendlyName "GridTile test" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
    }
    $pwd = ConvertTo-SecureString -String "gridtile" -Force -AsPlainText
    $pfx = Join-Path $root "build\GridTile_TemporaryKey.pfx"
    $cer = Join-Path $root "build\GridTile_TemporaryKey.cer"
    Export-PfxCertificate -Cert $cert -FilePath $pfx -Password $pwd | Out-Null
    Export-Certificate -Cert $cert -FilePath $cer | Out-Null
    $signed = $out -replace "\.msix$", "-testsigned.msix"
    Copy-Item $out $signed -Force
    $signtool = Get-ChildItem "C:\Program Files (x86)\Windows Kits\10\bin" -Recurse `
        -Filter signtool.exe | Where-Object { $_.FullName -match "x64" } |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
    & $signtool sign /fd SHA256 /f $pfx /p gridtile /td SHA256 $signed
    # trust it for the current user so Add-AppxPackage accepts it
    Import-Certificate -FilePath $cer -CertStoreLocation Cert:\CurrentUser\TrustedPeople | Out-Null
    Write-Host "signed (test): $signed"
    Write-Host "install with:  Add-AppxPackage '$signed'"
}
