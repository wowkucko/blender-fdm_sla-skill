# Client for the "Freebuff Bridge" add-on (newline-delimited JSON on 127.0.0.1).
#   .\bridge.ps1 ping
#   .\bridge.ps1 exec -File script.py                 (script sets `result`)
#   .\bridge.ps1 view -Args_ @{ path='C:\...\v.png'; layout='triple' }
param(
    [string]$Type = 'ping',
    [string]$File,
    [hashtable]$Args_ = @{},
    [int]$Port = 9876,
    [double]$Wait = 20
)
$cmd = @{ type = $Type; wait = $Wait } + $Args_
if ($File) { $cmd.code = [IO.File]::ReadAllText((Resolve-Path $File).Path, [Text.Encoding]::UTF8) }
$json = ($cmd | ConvertTo-Json -Depth 6 -Compress) + "`n"

$client = New-Object Net.Sockets.TcpClient
try {
    $client.Connect('127.0.0.1', $Port)
    $stream = $client.GetStream()
    $stream.ReadTimeout = [int](($Wait + 5) * 1000)
    $bytes = (New-Object Text.UTF8Encoding $false).GetBytes($json)
    $stream.Write($bytes, 0, $bytes.Length)
    $line = (New-Object IO.StreamReader($stream, [Text.Encoding]::UTF8)).ReadLine()
} finally { $client.Close() }

$reply = $line | ConvertFrom-Json
if (-not $reply.ok) { "BLENDER ERROR (busy=$($reply.busy)): $($reply.error)"; exit 1 }
$reply | ConvertTo-Json -Depth 10
