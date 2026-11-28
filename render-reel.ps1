param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][ValidateRange(1,10000)][int]$Frames,
    [Parameter(Mandatory=$true)][ValidateRange(1,120)][double]$Fps,
    [ValidateSet('Fast','Full')][string]$Profile = 'Fast',
    [ValidateRange(60,7200)][int]$Timeout,
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,80}\.mp4$')][string]$OutputName,
    [string]$Report,
    [switch]$PlanOnly
)

$ErrorActionPreference = 'Stop'
$presets = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'config\reels-render-presets.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$profileKey = $Profile.ToLowerInvariant()
if (-not $PSBoundParameters.ContainsKey('Timeout')) {
    $Timeout = if ($profileKey -eq 'fast') { 900 } else { 5400 }
}
$owner = [guid]::NewGuid().ToString()
if (-not $OutputName) { $OutputName = 'Reel_{0}_{1}.mp4' -f $profileKey,$owner.Substring(0,12) }

$renderArguments = [ordered]@{
    owner = $owner
    scene = $Scene
    expected_frames = $Frames
    framerate = $Fps
    timeout_seconds = $Timeout
    output_name = $OutputName
}
foreach ($setting in $presets.PSObject.Properties[$profileKey].Value.PSObject.Properties) {
    $renderArguments[$setting.Name] = $setting.Value
}
$argumentsJson = $renderArguments | ConvertTo-Json -Depth 5
if ($PlanOnly) {
    $argumentsJson
    exit 0
}

$reportPath = $null
if ($Report) {
    $reportPath = [IO.Path]::GetFullPath($Report)
    if (Test-Path -LiteralPath $reportPath) { throw "Report already exists: $reportPath" }
    if (-not (Test-Path -LiteralPath (Split-Path -Parent $reportPath) -PathType Container)) {
        throw "Report directory does not exist: $reportPath"
    }
}

$argumentsFile = [IO.Path]::GetTempFileName()
$receiptFile = [IO.Path]::GetTempFileName()
try {
    [IO.File]::WriteAllText($argumentsFile, $argumentsJson, [Text.UTF8Encoding]::new($false))
    $mcp = Join-Path $PSScriptRoot 'run-mcp.ps1'
    & $mcp -Root $Root -Tool background_render_scene -ArgumentsFile $argumentsFile -Output $receiptFile -Timeout ($Timeout + 60) | Out-Null
    $runExit = $LASTEXITCODE
    $receipt = $null
    if ((Get-Item -LiteralPath $receiptFile).Length -gt 0) {
        $receipt = Get-Content -LiteralPath $receiptFile -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    $response = $receipt.content | Where-Object type -eq 'text' | Select-Object -First 1
    if ($runExit -ne 0 -or $receipt.is_error -or -not $response) {
        if ($response) { throw $response.text }
        throw "S2FM render exited with code $runExit."
    }
    $video = $response.text | ConvertFrom-Json
    if (-not $video.full_decode_passed -or -not (Test-Path -LiteralPath $video.video -PathType Leaf)) {
        throw 'S2FM did not return a fully decoded MP4.'
    }
    if ($reportPath) { [IO.File]::Copy($receiptFile, $reportPath, $false) }
    $video.video
}
finally {
    Remove-Item -LiteralPath $argumentsFile, $receiptFile -ErrorAction SilentlyContinue
}
