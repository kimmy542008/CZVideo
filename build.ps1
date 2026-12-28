Attempting to perform the InitializeDefaultDrives operation on the 'FileSystem' provider failed.
param([Parameter(Mandatory)][string]$FFmpegRoot)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --noconfirm --onedir --windowed --name CZVideo --icon app.ico --add-data 'brand.jpg;.' --add-data 'app.ico;.' desk.py
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
foreach ($file in 'bin/ffmpeg.exe','bin/ffprobe.exe','LICENSE') {
 Copy-Item -LiteralPath (Join-Path $FFmpegRoot $file) -Destination dist/CZVideo
}
Copy-Item README.md dist/CZVideo
Copy-Item LICENSE dist/CZVideo/CZVideo-LICENSE.txt
wix build setup.wxs -arch x64 -o CZVideo-1.0.0-x64.msi
if ($LASTEXITCODE) { throw 'WiX failed' }
