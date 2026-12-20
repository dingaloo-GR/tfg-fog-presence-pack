<# : Batch part. PowerShell sees this block as a comment.
@echo off
setlocal
title Dingaloo's NPCs in TerraFirmaGreg updater
set "DINGPACK_SELF=%~f0"
set "DINGPACK_MODE="
if /i "%~1"=="/list" set "DINGPACK_MODE=list"
if /i "%~1"=="/makeindex" (set "DINGPACK_MODE=makeindex" & set "DINGPACK_ZIP=%~f2")
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:DINGPACK_SELF)))"
set "DINGPACK_RC=%errorlevel%"
echo.
pause
exit /b %DINGPACK_RC%
#>

# ---------------------------------------------------------------------------
# Dingaloo's NPCs in TerraFirmaGreg one-click updater (DingBox Games).
# Finds the CurseForge profile, asks GitHub for the newest release of the pack
# and updates only the files the pack itself ships. Your worlds, settings and
# own mods are left alone; replaced files go to a backup folder, never deleted.
# Owner tools:  Update-Pack.cmd /list             (show the profiles it finds)
#               Update-Pack.cmd /makeindex X.zip  (write pack-index.txt for a release)
# https://github.com/dingaloo-GR/tfg-fog-presence-pack#update-with-one-click
# ---------------------------------------------------------------------------
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}

$Repo      = if ($env:DINGPACK_REPO) { $env:DINGPACK_REPO } else { 'dingaloo-GR/tfg-fog-presence-pack' }
$Api       = if ($env:DINGPACK_API) { $env:DINGPACK_API } else { 'https://api.github.com' }
$PackName  = "Dingaloo's NPCs in TerraFirmaGreg"
$IndexName = 'pack-index.txt'             # optional release asset: lets us download only what changed
$OurJar    = 'dingaloos_npcs-*.jar'
$OurJars   = @('dingaloos_npcs-*.jar', 'dingaloos_gregtech_adjustments-*.jar', 'dingaloos_technology-*.jar', 'dingaloos_optimizations-*.jar')
$Headers   = @{ 'User-Agent' = 'DingBoxPackUpdater'; 'Accept' = 'application/vnd.github+json' }
# Paths in the profile folder that are never written, moved or deleted.
$Protected = '^(saves|screenshots|xaero|journeymap|logs|crash-reports|pack-updater)/|^(options\.txt|optionsof\.txt|optionsshaders\.txt|servers\.dat)$'

function Say([string]$Text, [string]$Color = 'Gray') { Write-Host $Text -ForegroundColor $Color }
function Done([string]$Text, [string]$Color = 'Yellow', [int]$Code = 1) { Write-Host ''; Write-Host $Text -ForegroundColor $Color; exit $Code }
function Get-Sha([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $stream = [IO.File]::OpenRead($Path)
        try { $hash = $sha.ComputeHash($stream) } finally { $stream.Dispose() }
        ([BitConverter]::ToString($hash) -replace '-', '').ToLowerInvariant()
    } finally { $sha.Dispose() }
}
function Get-AssetSha($Asset) { if ("$($Asset.digest)" -match '^sha256:([0-9a-f]{64})$') { $Matches[1] } else { '' } }
function Get-JarVersion([string]$Name) { $Name -replace '^dingaloos_npcs-|\.jar$', '' }
function Join-Rel([string]$Root, [string]$Rel) { [IO.Path]::Combine($Root, $Rel.Replace('/', '\')) }
function Test-SafeRel([string]$Rel) { -not ($Rel -match '(^|/)\.\.(/|$)|:|^/|\\') }
function Copy-To([string]$From, [string]$To) { [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($To)); [IO.File]::Copy($From, $To, $true) }
function Move-To([string]$From, [string]$To) { [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($To)); [IO.File]::Move($From, $To) }

# --- pack index: "cf project:file" lines and "file <sha256> <path under overrides/>" lines ---
function New-Index { @{ tag = ''; version = ''; cf = @(); files = @{} } }
function Read-Index([string]$Path) {
    $ix = New-Index
    foreach ($l in [IO.File]::ReadAllLines($Path)) {
        if     ($l -match '^file ([0-9a-f]{64}) (.+)$') { $ix.files[$Matches[2]] = $Matches[1] }
        elseif ($l -match '^cf (\d+):(\d+)$')           { $ix.cf += $Matches[1] + ':' + $Matches[2] }
        elseif ($l -match '^(tag|version) (.+)$')       { $ix[$Matches[1]] = $Matches[2] }
    }
    $ix
}
function Write-Index($Ix, [string]$Path) {
    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add("# $PackName pack index: CurseForge mods (project:file) and SHA-256 of each file in overrides/")
    if ($Ix.tag) { $lines.Add('tag ' + $Ix.tag) }
    $lines.Add('version ' + $Ix.version)
    foreach ($c in $Ix.cf) { $lines.Add('cf ' + $c) }
    $keys = [string[]]@($Ix.files.Keys); [Array]::Sort($keys, [StringComparer]::Ordinal)
    foreach ($k in $keys) { $lines.Add('file ' + $Ix.files[$k] + ' ' + $k) }
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path))
    [IO.File]::WriteAllLines($Path, $lines)
}
function Get-ZipIndex([string]$ZipPath) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($ZipPath)
    try {
        $ix = New-Index
        $r = New-Object IO.StreamReader($zip.GetEntry('manifest.json').Open())
        $m = $r.ReadToEnd() | ConvertFrom-Json; $r.Close()
        $ix.version = [string]$m.version
        $ix.cf = @($m.files | ForEach-Object { '' + $_.projectID + ':' + $_.fileID })
        $sha = [Security.Cryptography.SHA256]::Create()
        foreach ($e in $zip.Entries) {
            $name = $e.FullName.Replace('\', '/')
            if (-not $name.StartsWith('overrides/') -or $name.EndsWith('/')) { continue }
            $s = $e.Open()
            try { $h = $sha.ComputeHash($s) } finally { $s.Close() }
            $ix.files[$name.Substring(10)] = ([BitConverter]::ToString($h) -replace '-', '').ToLower()
        }
        $ix
    } finally { $zip.Dispose() }
}
function Save-FromZip([string]$ZipPath, $Wanted, [string]$Dest) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($ZipPath)
    try {
        foreach ($e in $zip.Entries) {
            $name = $e.FullName.Replace('\', '/')
            if (-not $name.StartsWith('overrides/') -or -not $Wanted.ContainsKey($name.Substring(10))) { continue }
            $out = Join-Rel $Dest $name.Substring(10)
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($out))
            [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $out, $true)
        }
    } finally { $zip.Dispose() }
}

# --- downloads (checked against the SHA-256 GitHub publishes for each asset) ---
function Save-Url([string]$Url, [string]$Dest, [string]$Sha) {
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Dest))
    $wc = New-Object Net.WebClient
    $wc.Headers['User-Agent'] = 'DingBoxPackUpdater'
    try { $wc.DownloadFile($Url, $Dest) } finally { $wc.Dispose() }
    if ($Sha -and (Get-Sha $Dest) -ne $Sha) { throw "The download of $([IO.Path]::GetFileName($Dest)) came out damaged (its checksum doesn't match)." }
}
function Get-PackZip {
    if (-not $zipAsset) { throw 'The newest release has no pack .zip attached. Tell Dingaloo.' }
    $p = Join-Path $tmp $zipAsset.name
    if (Test-Path -LiteralPath $p) { return $p }
    if ($env:DINGPACK_LOCAL_ZIP) {   # testing only: use a local copy, still checked against GitHub's checksum
        if ((Get-Sha $env:DINGPACK_LOCAL_ZIP) -ne (Get-AssetSha $zipAsset)) { throw 'DINGPACK_LOCAL_ZIP does not match the release zip.' }
        Copy-To $env:DINGPACK_LOCAL_ZIP $p; return $p
    }
    Say ("Downloading the full pack ({0:N0} MB). This can take a few minutes..." -f ($zipAsset.size / 1MB))
    Save-Url $zipAsset.browser_download_url $p (Get-AssetSha $zipAsset)
    $p
}

# --- finding the CurseForge profile ---
function Get-InstanceRoots {
    if ($env:DINGPACK_INSTANCES) { return @($env:DINGPACK_INSTANCES) }   # testing: look only here
    $roots = @()
    # CurseForge app > Settings > Minecraft > modding folder, saved as "minecraftRoot" in %APPDATA%\CurseForge\storage.json
    try {
        $st = Get-Content -LiteralPath (Join-Path $env:APPDATA 'CurseForge\storage.json') -Raw | ConvertFrom-Json
        $root = ($st.'minecraft-settings' | ConvertFrom-Json).minecraftRoot
        if ($root) { $roots += (Join-Path $root 'Instances') }
    } catch {}
    @($roots + (Join-Path $env:USERPROFILE 'curseforge\minecraft\Instances')) | Select-Object -Unique
}
function Read-Profile([string]$Dir) {
    $info = $null
    $f = Join-Path $Dir 'minecraftinstance.json'
    if (Test-Path -LiteralPath $f) { try { $info = Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json } catch {} }
    $mods = Join-Path $Dir 'mods'
    $jars = @(); if (Test-Path -LiteralPath $mods) { $jars = @(Get-ChildItem -LiteralPath $mods -Filter $OurJar -File | ForEach-Object { $_.Name }) }
    $allOurJars = @()
    if (Test-Path -LiteralPath $mods) {
        foreach ($pat in $OurJars) {
            $allOurJars += @(Get-ChildItem -LiteralPath $mods -Filter $pat -File | ForEach-Object { $_.Name })
        }
        $allOurJars = @($allOurJars | Select-Object -Unique)
    }
    [pscustomobject]@{
        Dir         = $Dir
        Name        = if ($info -and $info.name) { [string]$info.name } else { Split-Path $Dir -Leaf }
        PackName    = if ($info -and $info.manifest) { [string]$info.manifest.name } else { '' }
        PackVersion = if ($info -and $info.manifest) { [string]$info.manifest.version } else { '' }
        Info        = $info
        Jars        = $jars
        AllOurJars  = $allOurJars
    }
}
function Find-Profiles {
    $dirs = @()
    foreach ($r in Get-InstanceRoots) { if (Test-Path -LiteralPath $r) { $dirs += @(Get-ChildItem -LiteralPath $r -Directory | ForEach-Object { $_.FullName }) } }
    if (-not $env:DINGPACK_INSTANCES) {
        # CurseForge's own list of profiles, in case one lives somewhere else
        try {
            $raw = Get-Content -LiteralPath (Join-Path $env:APPDATA 'CurseForge\agent\GameInstances\MinecraftGameInstance.json') -Raw
            foreach ($m in [regex]::Matches($raw, '"installPath"\s*:\s*"((?:[^"\\]|\\.)*)"')) { $dirs += [regex]::Unescape($m.Groups[1].Value) }
        } catch {}
    }
    $seen = @{}
    foreach ($d in $dirs) {
        $d = $d.TrimEnd('\')
        if ($seen[$d] -or -not (Test-Path -LiteralPath $d -PathType Container)) { continue }
        $seen[$d] = $true
        $p = Read-Profile $d
        if ($p.Jars -or $p.Name -like '*Dingaloo*' -or $p.PackName -like '*Dingaloo*') { $p }
    }
}
function Select-Profile {
    $found = @(Find-Profiles)
    if ($found.Count -eq 1) { return $found[0] }
    if ($found.Count -gt 1) {
        Say "I found more than one profile that looks like ${PackName}:" 'White'
        for ($i = 0; $i -lt $found.Count; $i++) {
            $p = $found[$i]
            $what = if ($p.Jars) { "Dingaloo's NPCs " + (Get-JarVersion $p.Jars[0]) } else { "no Dingaloo's NPCs" }
            Say ("  {0}) {1}   ({2})" -f ($i + 1), $p.Name, $what) 'White'
            Say ("       {0}" -f $p.Dir) 'DarkGray'
        }
        while ($true) {
            $a = Read-Host 'Type the number of the one you play and press Enter (just Enter = stop)'
            if (-not $a -or -not $a.Trim()) { Done 'OK, stopped. Nothing was changed.' 'Yellow' 0 }
            $n = 0
            if ([int]::TryParse($a.Trim(), [ref]$n) -and $n -ge 1 -and $n -le $found.Count) { return $found[$n - 1] }
            Say "  That's not one of the numbers above." 'Red'
        }
    }
    Say "I couldn't find your $PackName profile by myself." 'Yellow'
    Say 'A window will open: pick your profile folder.'
    Say '(To see where it is: in CurseForge, right-click the profile -> Open Folder.)'
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "Pick your $PackName profile folder (the one with the `"mods`" folder in it)"
    $top = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true }
    if ($dlg.ShowDialog($top) -ne 'OK') { Done 'No folder picked, so I stopped. Nothing was changed.' }
    if (-not (Test-Path -LiteralPath (Join-Path $dlg.SelectedPath 'mods'))) { Done "That folder has no 'mods' folder in it, so it isn't a Minecraft profile. Nothing was changed." }
    Read-Profile $dlg.SelectedPath
}

# --- is Minecraft running from this profile? (the game is started with --gameDir <profile folder>) ---
function Test-GameRunning([string]$Dir) {
    $want = [IO.Path]::GetFullPath($Dir).TrimEnd('\')
    foreach ($p in Get-CimInstance Win32_Process) {
        if ($p.ProcessId -eq $PID -or "$($p.CommandLine)" -notmatch '--gameDir\s+(?:"([^"]+)"|(\S+))') { continue }
        $gd = if ($Matches[1]) { $Matches[1] } else { $Matches[2] }
        try { if ([IO.Path]::GetFullPath($gd).TrimEnd('\') -eq $want) { return $true } } catch {}
    }
    $false
}
function Assert-GameClosed([string]$Dir) {
    $running = $null
    try { $running = Test-GameRunning $Dir } catch {}
    if ($null -eq $running) {
        if ((Read-Host 'Is Minecraft closed? (y/n)') -notmatch '^\s*y') { Done 'Close Minecraft first, then run me again. Nothing was changed.' }
    } elseif ($running) {
        Done ("Minecraft is running from this profile right now.`n" +
              "Close the game completely (Quit Game, then close the launcher window if it stays open),`n" +
              "then run me again. Nothing was changed.")
    }
}

# --- CurseForge mods: how many of the new pack's changes this profile doesn't have (-1 = can't tell) ---
function Get-CurseForgeChanges($Info, $Old, $New, [string]$Dir) {
    $was = @{}; $has = @{}; $want = @{}
    if ($Info -and $Info.manifest -and $Info.manifest.files) { foreach ($f in $Info.manifest.files) { $was['' + $f.projectID] = '' + $f.fileID } }
    elseif ($Old) { foreach ($c in $Old.cf) { $k, $v = $c -split ':'; $was[$k] = $v } }
    if ($Info -and $Info.installedAddons) { foreach ($a in $Info.installedAddons) { $has['' + $a.addonID] = $a } }
    if ($was.Count -eq 0 -and $has.Count -eq 0) { return -1 }
    foreach ($c in $New.cf) { $k, $v = $c -split ':'; $want[$k] = $v }
    $n = 0
    foreach ($k in $want.Keys) {
        $installedId = [string]$has[$k].installedFile.id
        if ($was[$k] -ne $want[$k] -and $installedId -ne $want[$k]) { $n++ }
    }
    foreach ($k in $was.Keys) {
        if ($want.ContainsKey($k) -or ($has.Count -gt 0 -and -not $has.ContainsKey($k))) { continue }
        # CurseForge can still list a JAR as installed after the file has been disabled.
        $name = [string]$has[$k].installedFile.fileName
        if ($name -match '^[^\\/:]+\.jar$') {
            $jar = Join-Path (Join-Path $Dir 'mods') $name
            if ((Test-Path -LiteralPath "$jar.disabled" -PathType Leaf) -and -not (Test-Path -LiteralPath $jar -PathType Leaf)) { continue }
        }
        $n++
    }
    $n
}
function Show-Notes([string]$Body) {
    $lines = @()
    foreach ($l in ($Body -split "`r?`n")) {
        if ($l -match '^#+\s*How to update') { break }
        $t = (($l -replace '\*\*|`|^#+\s*', '') -replace '\[([^\]]+)\]\([^)]+\)', '$1').Trim()
        if ($t -and $t -notmatch "^What's new") { $lines += $t }
    }
    if ($lines) { Say ''; Say "What's new in ${latestVersion}:" 'White'; $lines | Select-Object -First 12 | ForEach-Object { Say "  $_" } }
}
function Show-List([string]$Title, $Items, [string]$Color = 'Gray') {
    if (-not $Items) { return }
    Say "  $Title" $Color
    $Items | Select-Object -First 8 | ForEach-Object { Say "    $_" }
    if (@($Items).Count -gt 8) { Say ("    ...and {0} more" -f (@($Items).Count - 8)) }
}

# =========================== main ===========================
$tmp = Join-Path $env:TEMP ('dingpack-update-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$applying = $false; $backup = ''
try {
    Write-Host ''
    Say "  $PackName updater (DingBox Games)" 'Cyan'
    Say '  ------------------------------------------------' 'Cyan'
    Write-Host ''

    if ($env:DINGPACK_MODE -eq 'makeindex') {
        $ix = Get-ZipIndex $env:DINGPACK_ZIP
        $out = Join-Path (Split-Path $env:DINGPACK_ZIP) $IndexName
        Write-Index $ix $out
        Done ("Wrote $out ($($ix.files.Count) files, $($ix.cf.Count) CurseForge mods).`nAttach it to the release next to the zip.") 'Green' 0
    }
    if ($env:DINGPACK_MODE -eq 'list') {
        Say 'Looking in:'; Get-InstanceRoots | ForEach-Object { Say "  $_" 'DarkGray' }
        Say 'Profiles that look like the pack:'
        foreach ($p in @(Find-Profiles)) { Say "  $($p.Name)  [$($p.Jars -join ', ')]" 'White'; Say "    $($p.Dir)" 'DarkGray' }
        exit 0
    }

    # 1. Which profile?
    $prof = Select-Profile
    $inst = $prof.Dir
    $stateDir  = Join-Path $inst 'pack-updater'
    $stateFile = Join-Path $stateDir 'installed.txt'
    $old = $null
    if (Test-Path -LiteralPath $stateFile) { $old = Read-Index $stateFile }
    Say "Your profile: $($prof.Name)" 'White'
    Say "  $inst" 'DarkGray'
    Say ("  Dingaloo's NPCs: " + $(if ($prof.Jars) { ($prof.Jars | ForEach-Object { Get-JarVersion $_ }) -join ', ' } else { 'not installed' }))
    if ($old -and $old.tag) { Say "  Last updated to: $($old.tag -replace '^v', '')" }
    elseif ($prof.PackVersion) { Say "  Installed from pack version: $($prof.PackVersion)" }

    # 2. Not while the game is running.
    Assert-GameClosed $inst

    # 3. What's the newest release?
    Write-Host ''
    Say 'Checking GitHub for the newest version...'
    try { $rel = Invoke-RestMethod -Uri "$Api/repos/$Repo/releases/latest" -Headers $Headers -TimeoutSec 30 }
    catch {
        Done ("I couldn't reach GitHub to check for updates.`n" +
              "Check that you're online, wait a minute and run me again. Nothing was changed.`n" +
              "(Details: $($_.Exception.Message))")
    }
    $tag = [string]$rel.tag_name
    $latestVersion = $tag -replace '^v', ''
    $assets = @{}; foreach ($a in $rel.assets) { $assets[$a.name] = $a }
    $zipAsset = @($rel.assets | Where-Object { $_.name -like '*.zip' })[0]
    Say "  Newest version: $latestVersion"

    if ($old -and $old.tag -eq $tag) { $new = $old }
    elseif ($assets[$IndexName]) {
        $f = Join-Path $tmp $IndexName
        Save-Url $assets[$IndexName].browser_download_url $f (Get-AssetSha $assets[$IndexName])
        $new = Read-Index $f
    } else {
        $z = Get-PackZip
        Say 'Reading the pack (this takes a minute)...'
        $new = Get-ZipIndex $z
    }
    $new.tag = $tag

    # 4. CurseForge-managed mods must come from the CurseForge app: don't update halfway.
    $cf = Get-CurseForgeChanges $prof.Info $old $new $inst
    if ($cf -ne 0) {
        Write-Host ''
        if ($cf -lt 0) { Say "I can't tell which CurseForge mods this profile has (its minecraftinstance.json is missing)," 'Yellow' }
        else { Say "The new version ($latestVersion) adds, removes or updates $cf of the pack's CurseForge mods." 'Yellow' }
        Say 'Those have to be installed by the CurseForge app itself, so I won''t update this profile halfway.' 'Yellow'
        Say 'Nothing was changed. Do this instead (about 5 minutes):' 'White'
        Say "  1. Download the new pack: $($zipAsset.browser_download_url)"
        Say "  2. In CurseForge go to Minecraft, click 'Create Custom Profile', then"
        Say "     'import a previously exported profile', and pick that zip."
        Say "  3. Open your OLD profile's folder (right-click it -> Open Folder) and copy"
        Say "     'saves', 'xaero' and 'options.txt' into the NEW profile's folder."
        Say '  4. Play the new profile. Next time, run me again and pick the new one.'
        if ((Read-Host "`nType y and press Enter to open the download now (or just press Enter)") -match '^\s*y') { Start-Process $zipAsset.browser_download_url }
        exit 1
    }

    # 5. Work out what to change. Mods the pack ships are always checked. Other pack files only
    #    when the pack changed them since the last update, and only if you didn't change them too.
    $baseline = if ($old) { $old.files } else { $null }
    $check = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($k in $new.files.Keys) { if ($k.StartsWith('mods/') -or ($baseline -and $baseline[$k] -ne $new.files[$k])) { [void]$check.Add($k) } }
    if ($baseline) { foreach ($k in $baseline.Keys) { if (-not $new.files.ContainsKey($k)) { [void]$check.Add($k) } } }
    foreach ($j in $prof.AllOurJars) { [void]$check.Add('mods/' + $j) }

    $todo = New-Object System.Collections.Generic.List[object]
    foreach ($rp in $check) {
        if ($rp -match $Protected -or -not (Test-SafeRel $rp)) { continue }
        $path = Join-Rel $inst $rp
        $disk = if (Test-Path -LiteralPath $path -PathType Leaf) { Get-Sha $path } else { '' }
        $want = [string]$new.files[$rp]
        $was  = if ($baseline) { [string]$baseline[$rp] } else { '' }
        $isMod = $rp.StartsWith('mods/')
        $act = ''
        if ($want) {
            if ($disk -eq $want) { continue }
            if ($isMod -and -not $disk -and (Test-Path -LiteralPath "$path.disabled")) { continue }   # you disabled it in CurseForge
            if ($isMod -or ($baseline -and (-not $disk -or $disk -eq $was))) { $act = if ($disk) { 'replace' } else { 'add' } }
            elseif ($baseline) { $act = 'keep' }    # you changed it and so did the pack: keep yours
            # first run (no record of the last update): only mods are updated, settings are left alone
        } elseif ($disk) {
            $isOurJar = $false
            foreach ($pat in $OurJars) { if ($rp -like "mods/$pat") { $isOurJar = $true; break } }
            if ($isOurJar -or ($was -and $disk -eq $was)) { $act = 'remove' }   # the pack dropped or re-versioned it
        }
        if ($act) { $todo.Add([pscustomobject]@{ Rel = $rp; Action = $act; Sha = $want }) }
    }

    if ($todo.Count -eq 0) {
        Write-Index $new $stateFile
        Done "You're up to date ($latestVersion). Nothing to do - have fun!" 'Green' 0
    }

    # 6. Fetch and check every new file before touching the profile.
    $stage = Join-Path $tmp 'files'
    $fromZip = @{}
    $haveZip = $zipAsset -and (Test-Path -LiteralPath (Join-Path $tmp $zipAsset.name))
    foreach ($t in $todo) {
        if ($t.Action -eq 'remove') { continue }
        $a = $assets[[IO.Path]::GetFileName($t.Rel)]
        if ($t.Rel.StartsWith('mods/') -and $a -and -not $haveZip) { Say "Downloading $($a.name)..."; Save-Url $a.browser_download_url (Join-Rel $stage $t.Rel) $t.Sha }
        else { $fromZip[$t.Rel] = $t.Sha }
    }
    if ($fromZip.Count) { Save-FromZip (Get-PackZip) $fromZip $stage }
    foreach ($t in $todo) {
        if ($t.Action -eq 'remove') { continue }
        $f = Join-Rel $stage $t.Rel
        if (-not (Test-Path -LiteralPath $f) -or (Get-Sha $f) -ne $t.Sha) { throw "The pack file $($t.Rel) doesn't match what the release says it should be." }
    }

    # 7. Apply. Old files are moved to a dated backup folder, never deleted.
    Assert-GameClosed $inst
    $stamp  = Get-Date -Format 'yyyy-MM-dd HH.mm.ss'
    $backup = Join-Path $stateDir "backup $stamp"
    $keptDir = Join-Path $stateDir "pack settings not applied $stamp"
    $applying = $true
    foreach ($t in $todo) {
        $path = Join-Rel $inst $t.Rel
        if ($t.Action -eq 'keep') { Copy-To (Join-Rel $stage $t.Rel) (Join-Rel $keptDir $t.Rel); continue }
        if (Test-Path -LiteralPath $path -PathType Leaf) { Move-To $path (Join-Rel $backup $t.Rel) }
        if ($t.Action -ne 'remove') { Copy-To (Join-Rel $stage $t.Rel) $path }
    }
    Write-Index $new $stateFile
    $applying = $false

    # 8. Tell him what happened.
    $gone  = @($todo | Where-Object { $_.Rel -like "mods/$OurJar" -and $_.Action -ne 'add' } | ForEach-Object { Get-JarVersion ($_.Rel -replace '^mods/') })
    $added = @($todo | Where-Object { $_.Rel -like "mods/$OurJar" -and $_.Action -ne 'remove' } | ForEach-Object { Get-JarVersion ($_.Rel -replace '^mods/') })
    $other = @($todo | Where-Object { $_.Rel -notlike "mods/$OurJar" })
    Write-Host ''
    Say "Done! Your profile is now on $latestVersion." 'Green'
    if ($added) { Say ("  Dingaloo's NPCs: " + $(if ($gone) { ($gone -join ', ') + ' -> ' } else { '' }) + ($added -join ', ')) 'White' }
    Show-List 'Added:'    @($other | Where-Object Action -eq 'add'     | ForEach-Object Rel)
    Show-List 'Updated:'  @($other | Where-Object Action -eq 'replace' | ForEach-Object Rel)
    Show-List 'Removed (the pack dropped them):' @($other | Where-Object Action -eq 'remove' | ForEach-Object Rel)
    $kept = @($other | Where-Object Action -eq 'keep' | ForEach-Object Rel)
    if ($kept) {
        Show-List 'The pack changed these settings, but you had changed them too, so I kept YOURS:' $kept 'Yellow'
        Say "    The pack's versions are here if you want them: $keptDir" 'DarkGray'
    }
    if (Test-Path -LiteralPath $backup) { Say "  Old files were moved (not deleted) to: $backup" 'DarkGray' }
    Say '  Your worlds, options, servers list and your own mods were not touched.' 'DarkGray'
    Show-Notes $rel.body
    Done 'Start the game from CurseForge as usual.' 'Green' 0
} catch {
    Write-Host ''
    Write-Host 'Something went wrong, so I stopped:' -ForegroundColor Red
    Write-Host ('  ' + $_.Exception.Message) -ForegroundColor Red
    if ($applying) { Write-Host "  The update was only partly done. Files it replaced are in: $backup" -ForegroundColor Yellow }
    else { Write-Host '  Nothing in your profile was changed.' }
    Write-Host '  Run me again in a minute. If it keeps happening, send Dingaloo a screenshot of this window.'
    exit 1
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
}
