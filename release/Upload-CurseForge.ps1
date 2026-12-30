<#
.SYNOPSIS
    Runs one CurseForge step (cf-mods or cf-pack) with the token loaded for this one process.
.DESCRIPTION
    Only for a version the owner approved for stable (RELEASE_CHANNELS.md R7): without that, both steps refuse and the
    token is not loaded. 100% of CurseForge uploads use CurseForge releaseType "beta" (NEVER "release", NEVER "alpha").
    Dry run unless -Execute is given; a dry run never touches the token. The token goes from the existing
    loader into CF_API_TOKEN, is read by release.py, and is removed again at the end. It is never shown or written.
.EXAMPLE
    .\release\Upload-CurseForge.ps1 -Step cf-mods -Version 1.1.0
.EXAMPLE
    .\release\Upload-CurseForge.ps1 -Step cf-pack -Version 1.1.0 -AcceptOpenItems 10 -Execute
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidateSet('cf-mods', 'cf-pack')][string]$Step,
    [string]$Version = '1.1.0',
    [string]$Out = '',
    [int]$AcceptOpenItems = -1,
    [int]$WaitMinutes = 40,
    [switch]$Execute
)
$ErrorActionPreference = 'Stop'
$cmd = @((Join-Path $PSScriptRoot 'release.py'), $Step, '--version', $Version, '--wait-minutes', $WaitMinutes)
if ($Out) { $cmd += @('--out', $Out) }
if ($AcceptOpenItems -ge 0) { $cmd += @('--accept-open-items', $AcceptOpenItems) }
$code = 1
try {
    if ($Execute) {
        $cmd += @('--execute', '--confirm', $Version)
        $store = Join-Path $env:USERPROFILE '.dingbox-secrets'
        $why = ''
        if (-not (Test-Path -LiteralPath (Join-Path $store 'load_cf_token.ps1'))) { $why = 'load_cf_token.ps1 is not there' }
        elseif (-not (Test-Path -LiteralPath (Join-Path $store 'cf_api_token.dpapi'))) { $why = 'cf_api_token.dpapi is not there' }
        else {
            $ask = @((Join-Path $PSScriptRoot 'release.py'), 'approval', '--version', $Version)
            if ($Out) { $ask += @('--out', $Out) }
            & python @ask
            if ($LASTEXITCODE -ne 0) { exit 1 }
            Remove-Item Env:CF_API_TOKEN -ErrorAction SilentlyContinue
            # Only the kind of error is shown, never its text.
            try { . (Join-Path $store 'load_cf_token.ps1') *> $null } catch { $why = 'the loader failed (' + $_.Exception.GetType().Name + '); the file opens only for the Windows user who made it' }
            if (-not $why -and [string]::IsNullOrWhiteSpace($env:CF_API_TOKEN)) { $why = 'the loader did not set CF_API_TOKEN' }
        }
        if ($why) {
            Write-Host "STOP: the CurseForge token could not be loaded from ${store}: $why. Nothing was uploaded."
            exit 1
        }
    }
    & python @cmd
    $code = $LASTEXITCODE
} finally {
    Remove-Item Env:CF_API_TOKEN -ErrorAction SilentlyContinue
}
exit $code
