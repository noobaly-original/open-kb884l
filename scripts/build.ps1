$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "Cleaning previous build/dist artifacts..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

Write-Host "Building --onedir bundle (for installer)..."
pyinstaller --noconfirm --clean --windowed --onedir `
    --name "open-kb884l" `
    --icon "assets\open-kb884l.ico" `
    --add-data "assets\open-kb884l.ico;assets" `
    --paths "." `
    open_kb884l\main.py

Write-Host "Building --onefile portable executable..."
pyinstaller --noconfirm --clean --windowed --onefile `
    --name "open-kb884l-0.1.1-portable" `
    --icon "assets\open-kb884l.ico" `
    --add-data "assets\open-kb884l.ico;assets" `
    --paths "." `
    open_kb884l\main.py

$IsccPaths = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)
$Iscc = $IsccPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
    throw "Inno Setup 6 (ISCC.exe) not found. Install JRSoftware.InnoSetup first."
}

Write-Host "Compiling Windows installer with $Iscc..."
& $Iscc "installer\open-kb884l.iss"

Write-Host "Build complete:"
Get-ChildItem "dist\open-kb884l\open-kb884l.exe", "dist\open-kb884l-0.1.1-portable.exe", "dist\installer\open-kb884l-Setup-0.1.1.exe"
