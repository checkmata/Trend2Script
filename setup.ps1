. "$PSScriptRoot\common.ps1"
if ((Get-PSDrive -Name $PSScriptRoot.Substring(0,1)).Free -lt 1GB) { throw 'Free several GB before installing.' }
docker info --format '{{.OSType}}'
if ($LASTEXITCODE) { throw 'Start Docker Desktop with Linux containers first.' }
python -m venv .trend-env
if ($LASTEXITCODE) { throw 'Install Python 3.12 with pip.' }
Invoke-TrendPython -m pip install -r requirements.txt
Invoke-TrendCompose pull
docker pull public.ecr.aws/lambda/python:3.12
if ($LASTEXITCODE) { throw 'Lambda runtime download failed.' }
Start-TrendStack
Invoke-TrendPython -m unittest -v
Write-Host 'Run .\start.ps1 next.'
