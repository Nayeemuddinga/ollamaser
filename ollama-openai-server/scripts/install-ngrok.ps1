# scripts/install-ngrok.ps1
$ngrokPath = "$env:USERPROFILE\ngrok\ngrok.exe"
if (!(Test-Path $ngrokPath)) {
    Write-Host "⬇️ Downloading ngrok..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\ngrok" | Out-Null
    Invoke-WebRequest -Uri "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip" -OutFile "$env:TEMP\ngrok.zip"
    Expand-Archive -Path "$env:TEMP\ngrok.zip" -DestinationPath "$env:USERPROFILE\ngrok" -Force
    Write-Host "✅ ngrok installed at $ngrokPath" -ForegroundColor Green
} else {
    Write-Host "✅ ngrok already installed" -ForegroundColor Green
}

# Auth (run once manually after signup)
Write-Host "💡 First time? Get token at https://dashboard.ngrok.com/get-started/your-authtoken"
Write-Host "Then run: & '$ngrokPath' config add-authtoken <YOUR_TOKEN>"

powershell -ExecutionPolicy Bypass -File scripts/install-ngrok.ps1
& "$env:USERPROFILE\ngrok\ngrok.exe" http 8000