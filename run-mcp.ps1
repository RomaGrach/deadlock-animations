param([Parameter(Mandatory=$true)][string]$Root,[string]$Tool,[string]$ArgumentsFile,[string]$CallsFile,[Parameter(Mandatory=$true)][string]$Output,[int]$Timeout=900)
$ErrorActionPreference = 'Stop'
$config = Get-Content -LiteralPath (Join-Path $Root 'machine.local.json') -Raw | ConvertFrom-Json
$bridge = Join-Path $config.runtime_root 's2fm-file-mcp'
$python = Join-Path $bridge '.venv\Scripts\python.exe'
$callArgs = @('-X','utf8',(Join-Path $bridge 'call.py'),'--output',[IO.Path]::GetFullPath($Output),'--timeout',$Timeout)
if ($Tool) { $callArgs += @('--tool',$Tool) }
if ($ArgumentsFile) { $callArgs += @('--arguments-file',[IO.Path]::GetFullPath($ArgumentsFile)) }
if ($CallsFile) { $callArgs += @('--calls-file',[IO.Path]::GetFullPath($CallsFile)) }
& $python @callArgs
exit $LASTEXITCODE
