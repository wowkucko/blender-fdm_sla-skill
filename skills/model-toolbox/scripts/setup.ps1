# Fetches the free tools of the model toolbox from their official places into %USERPROFILE%\blender-eszkozok (or $env:MODEL_TOOLS).
# powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1 [-Only plume,click,autoremesher,zanatomy]
# About 110 MB of download, 500 MB on disk. Every file is pinned to one version and checked by SHA-256. Nothing is installed into Blender or Windows.
param([string]$Only = '')
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$root = if ($env:MODEL_TOOLS) { $env:MODEL_TOOLS } else { Join-Path $env:USERPROFILE 'blender-eszkozok' }
$list = @(
  @{n='plume'; to='kod\plume'; test='chaines.py'; h='df2ccb415bc9e83b3fd384cb3329ca0f99193b1365a2b01bd82c9ff4dbeb2a2f'; u='https://extensions.blender.org/download/sha256:df2ccb415bc9e83b3fd384cb3329ca0f99193b1365a2b01bd82c9ff4dbeb2a2f/add-on-plume-alfatora-v3.49.0.zip'; l='Plume ALFATORA 3.49.0, GPL-3.0'},
  @{n='click'; to='kod\click'; test='__init__.py'; h='00280f6862d0847597abbfc20efaa12147f676ff31bea774411d66e1716f6f6c'; u='https://extensions.blender.org/download/sha256:00280f6862d0847597abbfc20efaa12147f676ff31bea774411d66e1716f6f6c/add-on-click-joints-v0.1.14.zip'; l='Click Joints 0.1.14, GPL-3.0'},
  @{n='autoremesher'; to='autoremesher'; test='autoremesher.exe'; h='f6184622cef84f0bcf032a0474df44e2076f4c10c159f1af0cb7230259af7476'; u='https://github.com/huxingyi/autoremesher/releases/download/1.2.0/autoremesher-1.2.0-win32-x86_64.zip'; l='AutoRemesher 1.2.0, MIT'},
  @{n='zanatomy'; to='zanatomy'; test='Z-Anatomy\Startup.blend'; h='e029688545627bd0214b269e1063143abb580aad72b2c2445d6d8a9a0d9da736'; u='https://raw.githubusercontent.com/Z-Anatomy/Models-of-human-anatomy/bb293be456f6d2245191f37752d14ec76894740d/Z-Anatomy.zip'; l='Z-Anatomy atlas, CC BY-SA 4.0, some parts non-commercial'})
$want = $Only -split '[, ]+' | Where-Object { $_ }; $bad = 0; New-Item -ItemType Directory -Force (Join-Path $root 'letoltes') | Out-Null
foreach ($x in $want) { if (@($list | ForEach-Object { $_.n }) -notcontains $x) { Write-Output "unknown name: $x"; exit 1 } }
foreach ($p in $list) {
  if ($want -and $want -notcontains $p.n) { continue }
  $dir = Join-Path $root $p.to; if (Test-Path (Join-Path $dir $p.test)) { Write-Output "present:   $($p.l)"; continue }
  $zip = Join-Path $root ('letoltes\' + $p.n + '.zip')
  try {
    if (-not (Test-Path $zip) -or (Get-FileHash $zip -Algorithm SHA256).Hash -ne $p.h) { Invoke-WebRequest -UseBasicParsing -Uri $p.u -OutFile $zip }
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $p.h) { Remove-Item $zip; throw 'the checksum does not match, the file was thrown away' }
    New-Item -ItemType Directory -Force $dir | Out-Null; Expand-Archive -Path $zip -DestinationPath $dir -Force
    $hit = Get-ChildItem $dir -Recurse -Filter (Split-Path $p.test -Leaf) | Select-Object -First 1; $sub = Get-ChildItem $dir
    if (-not (Test-Path (Join-Path $dir $p.test)) -and $hit -and $sub.Count -eq 1) { Get-ChildItem $sub[0].FullName -Force | Move-Item -Destination $dir; Remove-Item $sub[0].FullName }
    if (-not (Test-Path (Join-Path $dir $p.test))) { throw 'unexpected content' }
    Write-Output "ready:     $($p.l)"
  } catch { $bad++; Write-Output "FAILED:    $($p.n): $($_.Exception.Message)" }
}
$uv = @($env:UVTOOLS, "$env:ProgramFiles\UVtools\UVtoolsCmd.exe") | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if ($uv) { Write-Output "present:   UVtools ($uv)" } else { Write-Output 'missing:   UVtools (for checking sliced resin files); the user installs it: winget install PTRTECH.UVtools' }
exit $bad
