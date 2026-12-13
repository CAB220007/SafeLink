# SafeLink frontend in a local browser (Python required)
Set-Location $PSScriptRoot
Write-Host "SafeLink wird unter http://localhost:8000 bereitgestellt." -ForegroundColor Cyan
Start-Process "http://localhost:8000"
if (Get-Command py -ErrorAction SilentlyContinue) {
    py -m http.server 8000
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    python -m http.server 8000
} else {
    Write-Host "Python nicht gefunden. Oeffne index.html direkt im Browser." -ForegroundColor Yellow
}
