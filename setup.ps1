param(
    [string]$Root,
    [string]$GamePath,
    [string]$SdkPath,
    [string]$SdkArchive,
    [string]$ResourceDesk,
    [ValidateSet('all','s2fm','replay','momask','tooling')][string]$Features = 'all',
    [ValidateSet('both','codex','claude','none')][string]$Agent = 'both',
    [switch]$PlanOnly,
    [switch]$DeferNetworkPolicy
)
$ErrorActionPreference = 'Stop'
if (-not $Root) {
    if (Test-Path -LiteralPath 'F:\') { $Root = 'F:\DeadlockAnimations' }
    else {
        $disk = Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Free -gt 40GB } | Sort-Object @{Expression={if ($_.Name -eq 'C') { 0 } else { 1 }}; Descending=$true}, Free -Descending | Select-Object -First 1
        if (-not $disk) { throw 'Choose a drive with free space: -Root D:\DeadlockAnimations' }
        $Root = Join-Path $disk.Root 'DeadlockAnimations'
    }
}
$Root = [IO.Path]::GetFullPath($Root)
if ($PlanOnly) {
    Write-Output "Target: $Root"
    Write-Output "Features: $Features; agent: $Agent. No downloads, installs, app launches or GPU work."
    Write-Output 'Apply: .\setup.ps1 -Root <same-root> -Features <same-features>'
    exit 0
}
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Windows x64 PowerShell is required.' }
if ($Root -match "[^\x00-\x7F]|['\""@]" -or $Root -match '\\(?:Desktop|Documents|OneDrive)(?:\\|$)') {
    throw 'Choose a short ASCII target outside Desktop/Documents/OneDrive.'
}
New-Item -ItemType Directory -Path $Root -Force | Out-Null
$cache = Join-Path $Root 'cache'
New-Item -ItemType Directory -Path $cache -Force | Out-Null
$uvZip = Join-Path $cache 'uv-0.13.8.zip'
$uvHash = '529e78a9cec6cd7e3e014f7ecd8bda0c113969d4ed0f2efeedb85c30943325b8'
if (-not (Test-Path -LiteralPath $uvZip)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -UseBasicParsing -Uri 'https://releases.astral.sh/github/uv/releases/download/0.13.8/uv-x86_64-pc-windows-msvc.zip' -OutFile ($uvZip + '.part')
    Move-Item -LiteralPath ($uvZip + '.part') -Destination $uvZip
}
if ((Get-FileHash -LiteralPath $uvZip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $uvHash) { throw 'uv checksum mismatch; archive retained for inspection.' }
$uvDir = Join-Path $Root 'bootstrap-tools\uv-0.13.8'
if (-not (Test-Path -LiteralPath (Join-Path $uvDir 'uv.exe'))) { Expand-Archive -LiteralPath $uvZip -DestinationPath $uvDir }
$uv = Join-Path $uvDir 'uv.exe'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Root 'python'
$env:UV_CACHE_DIR = Join-Path $cache 'uv'
& $uv python install 3.12.8 --no-bin --no-registry
if ($LASTEXITCODE) { throw 'Managed Python installation failed; rerun this command to resume.' }
$pythonPath = (& $uv python find --managed-python 3.12.8 | Select-Object -Last 1).Trim()
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Managed Python not found.' }
$setupArgs = @('-X','utf8',(Join-Path $PSScriptRoot 'scripts\bootstrap.py'),'--root',$Root,'--uv',$uv,'--features',$Features,'--agent',$Agent)
if ($GamePath) { $setupArgs += @('--game',$GamePath) }
if ($SdkPath) { $setupArgs += @('--sdk',$SdkPath) }
if ($SdkArchive) { $setupArgs += @('--sdk-archive',$SdkArchive) }
if ($ResourceDesk) { $setupArgs += @('--resource-desk',$ResourceDesk) }
if ($DeferNetworkPolicy) { $setupArgs += '--defer-network-policy' }
& $pythonPath @setupArgs
exit $LASTEXITCODE
