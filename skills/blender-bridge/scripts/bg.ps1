# Runs one of the plugin's Python scripts in a separate background Blender (never in the user's window).
#   powershell -NoProfile -ExecutionPolicy Bypass -File bg.ps1 C:\...\scripts\check.py part.stl --option value
# Takes the newest installed Blender; set $env:BLENDER_EXE to force another one. The exit code is the script's.
$script = $args[0]; $rest = @($args | Select-Object -Skip 1)
$exe = $env:BLENDER_EXE
if (-not $exe) {
    $exe = Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue |
        Sort-Object { [version]([regex]::Match($_.FullName, 'Blender (\d+\.\d+)').Groups[1].Value) } | Select-Object -Last 1 -ExpandProperty FullName
}
if (-not $exe) { Write-Output 'No Blender found: set $env:BLENDER_EXE'; exit 2 }
if (-not $script -or -not (Test-Path $script)) { Write-Output "No such script: $script"; exit 2 }
& $exe -b --factory-startup --python-exit-code 1 -P $script -- @rest | Where-Object { $_ -and $_ -notmatch '^Blender |^Blender quit|nanobind|leaked|skipped' }
exit $LASTEXITCODE
