# Daily Muse jobs (BIZ16 a, BIZ17 a, BIZ18 note, 2 December 2026). Run by the Task Scheduler entry "Block4Block Muse jobs":
# once a day, and soon after start-up when the PC was off at that time. Each job only writes reports.
# BIZ18: every job runs twice, on the proxy (Muse) and on Inkling 2 Mini on this PC (MUSE_ENDPOINT=local), so we learn
# which backend is better for which job. Each pass's reports are copied to runs\dual\<date>\<backend>\ and its timing
# goes to runs\dual-ledger.jsonl; a Claude session scores the pairs (calibrate.py record) and fills DELEGATION_RULES.md.
# -Backends local runs one pass only, for a test by hand; the Task Scheduler passes nothing and runs both.
param([string[]]$Backends = @('proxy', 'local'))
$ErrorActionPreference = 'Continue'
$env:PYTHONUTF8 = '1'
$runs = 'C:\Block4Block-website\delegation\runs'
$log = Join-Path $runs 'daily-jobs.log'
$ledger = Join-Path $runs 'dual-ledger.jsonl'
$day = Get-Date -Format 'yyyy-MM-dd'
New-Item -ItemType Directory -Force -Path $runs | Out-Null
$strata = 'C:\Strata\terminal\current\bin\strata.cmd'
$env:STRATA_DATA_DIR = 'C:\Strata'

$server = 'C:\Block4Block-website\_b4b-server-queue-work\muse-jobs'
$marketing = 'C:\Block4Block-website\business\marketing\muse'
$jobs = @(
    @{ name = 'version-watch'; dir = $server;    args = @('version_watch.py');                 reports = "$server\reports\version-watch" },
    @{ name = 'config-draft';  dir = $server;    args = @('config_draft.py', '--to', 'latest'); reports = "$server\reports\config-draft" },
    @{ name = 'rule-drift';    dir = $server;    args = @('rule_drift.py');                    reports = "$server\reports\rule-drift" },
    @{ name = 'rule-check';    dir = $marketing; args = @('rule_check.py');                    reports = "$marketing\reports" }
)

function Test-Strata { try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8080/v1/models -TimeoutSec 5 | Out-Null; $true } catch { $false } }
# Strata takes most of the graphics card. Never start it while the owner plays or streams: skip the local pass instead.
function Get-BusyReason([bool]$strataUp) {
    # javaw is the Minecraft game itself (an open launcher alone doesn't count); obs is recording or streaming.
    $p = Get-Process -Name obs64, obs32, javaw -ErrorAction SilentlyContinue
    if ($p) { return 'running: ' + ((($p | ForEach-Object Name) | Sort-Object -Unique) -join ', ') }
    # 3 December 2026: the PC froze at 10:02 when this pass sent work to Strata (14 GB on the 16 GB card) while LM Studio
    # served andy-4.2 (9.5 GB) for the bot project. Any other model program on the card (LM Studio, Ollama...) skips
    # the pass, also when Strata is already up.
    # nvidia-smi gives no per-process memory on Windows, so read the GPU Process Memory counters: any process other than
    # Strata's engine holding over 2 GB of the card counts.
    $big = @()
    try {
        foreach ($s in (Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction Stop).CounterSamples) {
            if ($s.CookedValue -gt 2GB -and $s.InstanceName -match '^pid_(\d+)_') {
                $proc = Get-Process -Id ([int]$Matches[1]) -ErrorAction SilentlyContinue
                if ($proc -and $proc.Name -notmatch 'strata' -and $proc.Name -ne 'dwm')  # dwm: Windows' own desktop, always there
                 { $big += "$($proc.Name) ($([int]($s.CookedValue / 1MB)) MiB)" }
            }
        }
    } catch {}
    if ($big.Count) { return 'another program holds the graphics card: ' + (($big | Sort-Object -Unique) -join ', ') }
    if (-not $strataUp) {
        try { $used = [int](nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1) } catch { $used = 0 }
        if ($used -gt 3000) { return "graphics card busy: $used MiB in use" }
    }
    return ''
}

foreach ($backend in $Backends) {
    $startedStrata = $false
    if ($backend -eq 'local') {
        # 9 December: the local backend is Qwen4-35B-A3B on Unsloth's llama-server (endpoint-local.json), not Inkling in Strata.
        $env:MUSE_ENDPOINT = 'local'
        Push-Location $PSScriptRoot; $studio = ((& py -3 -c "import muse_run as m; print(m.studio_up())" | Out-String).Trim() -eq 'True'); Pop-Location
        $busy = Get-BusyReason $true
        if ($studio) {
            # BIZ23: Unsloth Studio already serves Qwen4, so muse_run uses its server; nothing new is loaded on the card.
            if ($busy -and $busy -notmatch '^running') { $busy = $null }
            if (-not $busy) { "$(Get-Date -Format s) using Unsloth Studio's Qwen4 server" | Add-Content $log }
        }
        if (-not $busy -and -not $studio) { Push-Location $PSScriptRoot; $busy = (& py -3 -c "import muse_run as m; print(m.gpu_busy())" | Out-String).Trim(); Pop-Location }
        if ($busy) {
            "$(Get-Date -Format s) local pass skipped, $busy" | Add-Content $log
            (@{ day = $day; backend = 'local'; skipped = $busy } | ConvertTo-Json -Compress) | Add-Content $ledger
            continue
        }
        if (-not $studio) {
            "$(Get-Date -Format s) starting Qwen4 (Unsloth llama-server)" | Add-Content $log
            Push-Location $PSScriptRoot
            try { & py -3 -c "import muse_run as m; m.prepare_local(m.load_endpoint())" 2>&1 | Out-String | Add-Content $log; $loaded = ($LASTEXITCODE -eq 0) } finally { Pop-Location }
            if (-not $loaded) { "$(Get-Date -Format s) Qwen4 did not load; local pass skipped" | Add-Content $log; continue }
            $startedStrata = $true   # unloaded again below
        }
    } else { Remove-Item Env:MUSE_ENDPOINT -ErrorAction SilentlyContinue }

    foreach ($j in $jobs) {
        $t0 = Get-Date
        "$(Get-Date -Format s) [$backend] start $($j.name)" | Add-Content $log
        Push-Location $j.dir
        try { & py -3 @($j.args) 2>&1 | Out-String | Add-Content $log; $code = $LASTEXITCODE } finally { Pop-Location }
        $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
        $dest = Join-Path $runs "dual\$day\$backend\$($j.name)"
        New-Item -ItemType Directory -Force -Path $dest | Out-Null
        if (Test-Path $j.reports) {
            Get-ChildItem $j.reports -File | Where-Object { $_.LastWriteTime -ge $t0 } | Copy-Item -Destination $dest
        }
        (@{ day = $day; backend = $backend; job = $j.name; exit = $code; seconds = $secs; snapshot = $dest } | ConvertTo-Json -Compress) | Add-Content $ledger
        "$(Get-Date -Format s) [$backend] exit $code after $secs s" | Add-Content $log
    }
    # Give the graphics card back for games and OBS when this script was the one that started Strata.
    if ($startedStrata) { Push-Location $PSScriptRoot; & py -3 -c "import muse_run as m; m.stop_local(m.load_endpoint())"; Pop-Location }
}
Remove-Item Env:MUSE_ENDPOINT -ErrorAction SilentlyContinue
