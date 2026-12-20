. "$PSScriptRoot\common.ps1"
Start-TrendStack
Invoke-TrendPython -m streamlit run dashboard.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --browser.gatherUsageStats=false
