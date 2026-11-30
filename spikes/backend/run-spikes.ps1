# Lance les 3 spikes back-end : installe les dependances, passe les tests,
# demarre chaque serveur sur le port 8080 et verifie /ping, /docs, la validation et /summarize.
#
# Usage, depuis spikes\backend :
#   .\run-spikes.ps1                 # les 3 spikes
#   .\run-spikes.ps1 -Spike fastapi  # un seul (fastapi, nestjs ou go)
#   .\run-spikes.ps1 -Spike go -Keep # laisse ce serveur allume pour tester a la main
#   .\run-spikes.ps1 -Bench          # mesure aussi les performances (outil dans bench\, demande Go)
#   .\run-spikes.ps1 -Audit          # audite aussi les dependances (pip-audit, npm audit, govulncheck)
#
# Si Windows bloque le script : powershell -ExecutionPolicy Bypass -File .\run-spikes.ps1

param(
    [ValidateSet("all", "fastapi", "nestjs", "go")]
    [string]$Spike = "all",
    [int]$Port = 8080,
    [switch]$Keep,
    [switch]$Bench,
    [switch]$Audit,
    [int]$Seconds = 8
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$results = @()

function Test-Tool($name) {
    return [bool](Get-Command $name -ErrorAction SilentlyContinue)
}

# Trouve un vrai Python : sous Windows, "python" peut etre un raccourci vers le Microsoft Store
function Find-Python {
    foreach ($line in @("py -3", "python", "python3")) {
        $candidate = $line -split " "
        if (-not (Test-Tool $candidate[0])) { continue }
        $vArgs = @($candidate | Select-Object -Skip 1) + "--version"
        try { $out = & $candidate[0] @vArgs 2>&1 } catch { continue }
        if ($LASTEXITCODE -eq 0 -and "$out" -match "Python 3") { return ,$candidate }
    }
    return $null
}

function Wait-Server($url, $seconds = 90) {
    $deadline = (Get-Date).AddSeconds($seconds)
    $lastError = ""
    while ((Get-Date) -lt $deadline) {
        try { return Invoke-RestMethod -Uri $url -TimeoutSec 5 } catch { $lastError = $_.Exception.Message; Start-Sleep -Seconds 1 }
    }
    Write-Host "  Derniere erreur sur $url : $lastError" -ForegroundColor Yellow
    return $null
}

function Get-StatusCode($scriptBlock) {
    try {
        $r = & $scriptBlock
        return [int]$r.StatusCode
    } catch {
        if ($_.Exception.Response) { return [int]$_.Exception.Response.StatusCode }
        return -1
    }
}

function Check-Server($name, $process) {
    $base = "http://127.0.0.1:$Port"
    Write-Host "  Demarrage du serveur (jusqu'a 90 s la premiere fois)..."
    $ping = Wait-Server "$base/ping"
    $pingOk = $ping -and $ping.status -eq "ok"
    $docs = Get-StatusCode { Invoke-WebRequest -Uri "$base/docs" -UseBasicParsing -TimeoutSec 5 }
    $bad = '{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[]}'
    $valid = '{"name":"demo","trigger":{"service":"timer","action":"every_day"},"reactions":[{"service":"discord","action":"send_message"}]}'
    $badCode = Get-StatusCode { Invoke-WebRequest -Uri "$base/workflows" -Method Post -Body $bad -ContentType "application/json" -UseBasicParsing -TimeoutSec 5 }
    $validCode = Get-StatusCode { Invoke-WebRequest -Uri "$base/workflows" -Method Post -Body $valid -ContentType "application/json" -UseBasicParsing -TimeoutSec 5 }
    $summary = $null
    try {
        $summary = Invoke-RestMethod -Uri "$base/summarize" -Method Post -Body '{"text":"Le serveur AREA lance les workflows tout seul, meme sans client ouvert."}' -ContentType "application/json; charset=utf-8" -TimeoutSec 60
    } catch { }
    $summaryOk = $summary -and $summary.summary

    Write-Host "  /ping            : $(if ($pingOk) { 'OK {"status":"ok"}' } else { 'ECHEC' })"
    Write-Host "  /docs            : HTTP $docs"
    Write-Host "  workflow valide  : HTTP $validCode (attendu 201)"
    Write-Host "  sans reaction    : HTTP $badCode (attendu 400)"
    Write-Host "  /summarize       : $(if ($summaryOk) { "OK ($($summary.provider)) : $($summary.summary)" } else { 'ECHEC' })"

    $ok = $pingOk -and $docs -eq 200 -and $validCode -eq 201 -and $badCode -eq 400 -and $summaryOk
    if ($Bench -and $ok) {
        if ($script:benchExe) {
            Write-Host "  Mesure de charge ($Seconds s, 50 connexions) :"
            Write-Host -NoNewline "    GET /ping       : "
            & $script:benchExe -url "$base/ping" -d "${Seconds}s" | Out-Host
            Write-Host -NoNewline "    POST /workflows : "
            & $script:benchExe -url "$base/workflows" -method POST -body $valid -d "${Seconds}s" | Out-Host
            if ($process -and -not $process.HasExited) {
                $process.Refresh()
                Write-Host "    Memoire du serveur : $([math]::Round($process.WorkingSet64 / 1MB)) Mo"
            }
        } else {
            Write-Host "  Mesure de charge ignoree : Go est necessaire pour construire l'outil." -ForegroundColor Yellow
        }
    }
    if ($Keep -and $Spike -ne "all") {
        Write-Host "  Serveur laisse allume sur $base (PID $($process.Id)). Arrete-le avec : Stop-Process -Id $($process.Id)" -ForegroundColor Yellow
    } elseif ($process -and -not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
    }
    return $ok
}

function Run-Step($name, $block) {
    Write-Host ""
    Write-Host "=== $name ===" -ForegroundColor Cyan
    $start = Get-Date
    try {
        $ok = @(& $block)[-1]
        $status = if ($ok -eq $true) { "OK" } else { "ECHEC" }
    } catch {
        Write-Host "  Erreur : $($_.Exception.Message)" -ForegroundColor Red
        $status = "ERREUR"
    }
    $duration = [math]::Round(((Get-Date) - $start).TotalSeconds)
    $script:results += [pscustomobject]@{ Spike = $name; Resultat = $status; Duree = "$duration s" }
}

$env:PORT = "$Port"

$script:benchExe = $null
if ($Bench -and (Test-Tool "go")) {
    $script:benchExe = Join-Path $env:TEMP "area-bench.exe"
    Push-Location "$root\bench"
    try { go build -o $script:benchExe . | Out-Host } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { $script:benchExe = $null }
}

# ---------- FastAPI ----------
if ($Spike -in "all", "fastapi") {
    Run-Step "FastAPI" {
        $py = Find-Python
        if (-not $py) { throw "Python 3 introuvable : installe-le (winget install Python.Python.3.12) puis rouvre le terminal" }
        $pyArgs = @($py | Select-Object -Skip 1)
        Push-Location "$root\fastapi"
        try {
            Write-Host "  $(& $py[0] @pyArgs --version)"
            if (-not (Test-Path ".venv\Scripts\python.exe")) {
                if (Test-Path ".venv") { Remove-Item -Recurse -Force ".venv" }
                & $py[0] @pyArgs -m venv .venv | Out-Host
                if ($LASTEXITCODE -ne 0) { throw "creation du .venv en echec" }
            }
            & .\.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "installation des dependances en echec" }
            Write-Host "  Tests :"
            & .\.venv\Scripts\python.exe -m pytest -q | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "tests en echec" }
            if ($Audit) {
                Write-Host "  Audit des dependances (pip-audit) :"
                & .\.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check pip-audit | Out-Host
                & .\.venv\Scripts\python.exe -m pip_audit -r requirements.txt | Out-Host
            }
            $p = Start-Process -FilePath ".\.venv\Scripts\python.exe" -ArgumentList "main.py" -PassThru -WindowStyle Hidden
            return Check-Server "FastAPI" $p
        } finally { Pop-Location }
    }
}

# ---------- NestJS ----------
if ($Spike -in "all", "nestjs") {
    Run-Step "NestJS" {
        if (-not (Test-Tool "node")) { throw "node introuvable : installe Node.js 20+" }
        Push-Location "$root\nestjs"
        try {
            Write-Host "  node $(node --version)"
            # reinstalle si package-lock.json a change depuis la derniere installation
            $installed = Get-Item "node_modules\.package-lock.json" -ErrorAction SilentlyContinue
            if (-not $installed -or (Get-Item "package-lock.json").LastWriteTime -gt $installed.LastWriteTime) {
                npm ci --no-audit --no-fund | Out-Host
                if ($LASTEXITCODE -ne 0) { throw "npm ci en echec" }
            }
            Write-Host "  Tests :"
            npm test --silent | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "tests en echec" }
            if ($Audit) {
                Write-Host "  Audit des dependances de production (npm audit --omit=dev) :"
                npm audit --omit=dev | Out-Host
                Write-Host "  Audit de toutes les dependances, developpement compris (npm audit) :"
                npm audit | Out-Host
            }
            npm run build --silent | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "build en echec" }
            $p = Start-Process -FilePath "node" -ArgumentList "dist/main.js" -PassThru -WindowStyle Hidden
            return Check-Server "NestJS" $p
        } finally { Pop-Location }
    }
}

# ---------- Go ----------
if ($Spike -in "all", "go") {
    Run-Step "Go" {
        if (-not (Test-Tool "go")) { throw "go introuvable : installe Go 1.22+" }
        Push-Location "$root\go"
        try {
            Write-Host "  $(go version)"
            Write-Host "  Tests :"
            go test ./... | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "tests en echec" }
            if ($Audit) {
                $vuln = Join-Path (go env GOPATH) "bin\govulncheck.exe"
                if (-not (Test-Path $vuln)) {
                    Write-Host "  Installation de govulncheck..."
                    go install golang.org/x/vuln/cmd/govulncheck@latest | Out-Host
                }
                Write-Host "  Audit (govulncheck) :"
                & $vuln ./... | Out-Host
            }
            $exe = Join-Path $env:TEMP "area-spike-go.exe"
            go build -o $exe . | Out-Host
            if ($LASTEXITCODE -ne 0) { throw "build en echec" }
            $p = Start-Process -FilePath $exe -PassThru -WindowStyle Hidden
            return Check-Server "Go" $p
        } finally { Pop-Location }
    }
}

Write-Host ""
Write-Host "=== Bilan ===" -ForegroundColor Cyan
$results | Format-Table -AutoSize
