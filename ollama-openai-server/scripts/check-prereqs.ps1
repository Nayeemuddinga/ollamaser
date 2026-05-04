# check-prereqs.ps1
Write-Host "🔍 Checking prerequisites..." -ForegroundColor Cyan

# Python 3.11+
$python = python --version 2>&1
if ($python -match "Python 3\.1[1-9]|Python 3\.[2-9][0-9]") {
    Write-Host "✅ $python" -ForegroundColor Green
} else {
    Write-Host "❌ Python 3.11+ required. Download: https://python.org" -ForegroundColor Red
    exit 1
}

# Git
if (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "✅ Git installed" -ForegroundColor Green
} else {
    Write-Host "❌ Git not found. Install: https://git-scm.com" -ForegroundColor Red
    exit 1
}

# Ollama
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    Write-Host "✅ Ollama installed" -ForegroundColor Green
    ollama list
} else {
    Write-Host "❌ Ollama not found. Install: https://ollama.com" -ForegroundColor Red
    exit 1
}

Write-Host "🎉 All prerequisites met!" -ForegroundColor Green


powershell -ExecutionPolicy Bypass -File check-prereqs.ps1