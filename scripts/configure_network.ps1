param([Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$PolicyScript,[Parameter(Mandatory=$true)][string]$Sdk)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath (Join-Path $Sdk 'game\bin\win64\deadlock.exe'))) { throw 'CSDK executable missing' }
if ($Python.Contains('"') -or $PolicyScript.Contains('"')) { throw 'Invalid path' }
$arguments = '-X utf8 "' + $PolicyScript + '"'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    & $Python -X utf8 $PolicyScript
    if ($LASTEXITCODE) { throw 'SDK-scoped network policy failed' }
} else {
    # Create the receipt as the caller so it remains readable after the elevated write.
    $receipt = Join-Path (Split-Path -Parent $PolicyScript) 'wfp_rules.json'
    if (-not (Test-Path -LiteralPath $receipt)) {
        $file = [IO.File]::Open($receipt, [IO.FileMode]::CreateNew)
        $file.Dispose()
    }
    # UAC is only for this SDK-scoped WFP helper. No editor is elevated.
    $child = Start-Process -FilePath $Python -ArgumentList $arguments -Verb RunAs -WindowStyle Hidden -Wait -PassThru
    if ($child.ExitCode) { throw 'SDK-scoped network policy failed or was declined' }
}
