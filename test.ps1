param([switch]$Integration)
. "$PSScriptRoot\common.ps1"
python -B -m unittest -v
if ($LASTEXITCODE) { throw 'Unit tests failed' }
if ($Integration) {
    Start-TrendStack
    Invoke-TrendPython pipeline.py demo
}
