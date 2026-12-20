# Actual Windows host only. Flax 1.13 does not compile the Windows cooker into its Linux editor.
# Only from rights-cleared private use of unmodified official downloads. No EULA autoaccept.
[CmdletBinding()]param()
$ErrorActionPreference = 'Stop'
if (-not [Runtime.InteropServices.RuntimeInformation]::IsOSPlatform([Runtime.InteropServices.OSPlatform]::Windows)) { throw 'Requires a Windows x64 host.' }
if ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture -ne [Runtime.InteropServices.Architecture]::X64) { throw 'Requires Windows x64.' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$build = Join-Path $root 'BuildTest'
if (Test-Path -LiteralPath $build) { throw 'BuildTest already exists; move prior output before starting.' }
$work = Join-Path $root '.flax-stage'; $null = New-Item -ItemType Directory -Force $work
$job = Join-Path $work ('win-' + [Guid]::NewGuid().ToString('N')); $null = New-Item -ItemType Directory $job
$vendor = 'https://vps3.flaxengine.com/store/builds/Package_1_13_07015'
function Install-PinnedArchive([string]$url,[string]$hash,[string]$algorithm,[string]$destination,[string]$name) {
  $zip = Join-Path $job ($name + '.zip')
  Invoke-WebRequest -Uri $url -OutFile $zip
  $actual = (Get-FileHash -LiteralPath $zip -Algorithm $algorithm).Hash
  if ($actual -ine $hash) { throw "Hash mismatch for $name" }
  $null = New-Item -ItemType Directory -Force $destination
  [IO.Compression.ZipFile]::ExtractToDirectory($zip,$destination,$true)
  Remove-Item -LiteralPath $zip
}
$engine = Join-Path $job 'engine'; $sdk = Join-Path $job 'sdk'
Install-PinnedArchive "$vendor/Editor.zip" 'b64466a9e23413a836330c69160ce312f5353cbb59d50a9315190b437059d264' 'SHA256' $engine 'editor'
Install-PinnedArchive "$vendor/Windows.zip" '01780dd721143092c31d42210835cb7868b38b02ba3b835db0b02ae981138e4c' 'SHA256' (Join-Path $engine 'Source/Platforms/Windows') 'windows'
Install-PinnedArchive 'https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-win-x64.zip' '0f6f74b00a3a610520f722ae54ef00fdd5039df797eae23f42ed705a0d7d156759ca4aedbf888f5039d60d75e9a547e330e03e3f73a567a06c519fb09237c282' 'SHA512' $sdk 'sdk'
$env:DOTNET_ROOT = $sdk; $env:PATH = "$sdk;$env:PATH"; $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'; $env:DOTNET_NOLOGO = '1'
if ((& (Join-Path $sdk 'dotnet.exe') --version) -ne '10.0.405') { throw 'Wrong .NET SDK.' }
$editor = Join-Path $engine 'Binaries/Editor/Win64/Release/FlaxEditor.exe'
if (-not (Test-Path -LiteralPath $editor -PathType Leaf)) { throw 'No Windows editor in official archive' }
function Run-Checked([string]$file,[string[]]$arguments,[string]$cwd,[string]$log,[int]$seconds) {
  $errlog = $log + '.err'
  $proc = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $cwd -PassThru -RedirectStandardOutput $log -RedirectStandardError $errlog
  if (-not $proc.WaitForExit($seconds*1000)) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue; throw "Timeout: $file" }
  $proc.WaitForExit()
  if ($proc.ExitCode -ne 0) { Get-Content -LiteralPath $log -Tail 40; Get-Content -LiteralPath $errlog -Tail 20; throw "Exit $($proc.ExitCode): $file" }
}
$editorLog = Join-Path $job 'cook.log'
Run-Checked $editor @('-project','GameProject','-headless','-mute','-null','-std','-build','Release.Windows') $root $editorLog 1200
$exe = Join-Path $build 'GameProject.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Cook did not emit BuildTest/GameProject.exe' }
$bytes = [IO.File]::ReadAllBytes($exe)
if ($bytes.Length -lt 256 -or $bytes[0] -ne 0x4d -or $bytes[1] -ne 0x5a) { throw 'Not an MZ/PE executable.' }
$off = [BitConverter]::ToInt32($bytes,0x3c)
if ($off -lt 0 -or $off+6 -gt $bytes.Length -or [BitConverter]::ToUInt32($bytes,$off) -ne 0x4550 -or [BitConverter]::ToUInt16($bytes,$off+4) -ne 0x8664) { throw 'Not a Windows x64 PE.' }
$gameLog = Join-Path $job 'game.log'
Run-Checked $exe @('-headless','-mute','-null','-std','-stalker-bootstrap-smoke') $build $gameLog 90
if (-not (Select-String -LiteralPath $gameLog -SimpleMatch 'Stalker: bootstrap ready' -Quiet)) { throw 'EXE ran but Bootstrap scene marker not observed on stdout.' }
$receipt = [ordered]@{ flax='1.13.7015.2'; sdk='10.0.405'; preset='Release.Windows'; architecture='PE32+ x64'; bootstrap='Stalker: bootstrap ready'; exeBytes=$bytes.Length; exeSha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash; gitCommit=(& git rev-parse HEAD); testedUtc=[DateTime]::UtcNow.ToString('o') }
$receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $work 'windows-receipt.json') -Encoding utf8
# User requested deleting the test build only after all checks pass. Only our unique temporary SDK/engine and own newly created build path are removed.
Remove-Item -LiteralPath $build -Recurse -Force
Remove-Item -LiteralPath $job -Recurse -Force
Write-Host 'PASS: cooked game ran on Windows x64; Bootstrap marker confirmed. BuildTest removed.'
