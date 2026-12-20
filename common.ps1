$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$py = Join-Path $PSScriptRoot '.trend-env\Scripts\python.exe'
function Invoke-TrendPython {
    if (!(Test-Path $py)) { throw 'Run .\setup.ps1 first' }
    & $py @args
    if ($LASTEXITCODE) { throw 'Trend2Script command failed. Read the error above.' }
}
function Invoke-TrendCompose {
    docker compose -p trend2script -f compose.trend.yml @args
    if ($LASTEXITCODE) { throw 'Check Docker Desktop and the Linux engine.' }
}
function Start-TrendStack {
    Invoke-TrendCompose up -d --pull never
    for ($i=0; $i -lt 60; $i++) {
        if (Test-NetConnection -ComputerName 127.0.0.1 -Port 4576 -InformationLevel Quiet -WarningAction SilentlyContinue) {
            Start-Sleep -Seconds 2
            Invoke-TrendPython pipeline.py setup
            return
        }
        Start-Sleep -Seconds 1
    }
    throw 'Floci did not open port 4576.'
}
