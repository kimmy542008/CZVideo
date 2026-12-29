param([string]$Arch="x64",[string]$FFmpeg,[string]$FFprobe,[switch]$Package)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if($Arch -notin 'x64','x86'){throw 'Unknown architecture'}
$out="out-$Arch"
New-Item -ItemType Directory -Force $out | Out-Null
$fx="$env:WINDIR\Microsoft.NET\Framework\v2.0.50727"
& "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /noconfig /nostdlib /codepage:65001 /target:winexe /platform:$Arch /optimize+ /win32icon:..\app.ico "/out:$out\CZVideo.exe" "/reference:$fx\mscorlib.dll" "/reference:$fx\System.dll" "/reference:$fx\System.Windows.Forms.dll" "/reference:$fx\System.Drawing.dll" CZVideo.cs
if($LASTEXITCODE){throw 'compiler failed'}
Copy-Item CZVideo.exe.config,README.txt,../LICENSE $out
Copy-Item $FFmpeg "$out/ffmpeg.exe"
Copy-Item $FFprobe "$out/ffprobe.exe"
Copy-Item (Join-Path (Split-Path $FFmpeg) "LICENSE") "$out/FFmpeg-License.txt"
if (!$Package){return}
$name="CZVideo-1.1.0-Compat-$Arch"
$xml=(Get-Content ../setup.wxs -Encoding UTF8 -Raw).Replace('Version="1.0.0"','Version="1.1.0"').Replace('dist\CZVideo\**',"$out\**").Replace('SourceFile="app.ico"','SourceFile="..\app.ico"').Replace('Name="CZVideo"', 'Name="CZVideoCompat"').Replace('郴州广电视频转换器','郴州广电视频转换器兼容版').Replace('AI 工作室视频转换器','AI 工作室视频转换器兼容版').Replace('Software\CZTV\CZVideo','Software\CZTV\CZVideoCompat').Replace('070599A2-D98C-4267-8229-20CA4B1DA3B6','74B69E16-71D7-4908-B095-1AD14DE1AE24').Replace('DBAB189A-7B11-484D-A41E-E261FA00FCB1','2C0D7ACF-5D64-46BE-803C-903A52B33154')
$xml | Set-Content -Encoding UTF8 "$Arch.wxs"
wix build "$Arch.wxs" -arch $Arch -o "$name.msi"
if($LASTEXITCODE){throw 'WiX failed'}
Compress-Archive -Path "$out/*" -DestinationPath "$name.zip" -Force -CompressionLevel Fastest
