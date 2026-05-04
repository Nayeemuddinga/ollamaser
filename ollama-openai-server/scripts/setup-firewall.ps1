# scripts/setup-firewall.ps1
Write-Host "🔐 Configuring Windows Firewall..." -ForegroundColor Cyan

$ports = @(8000, 11434)
foreach ($port in $ports) {
    $ruleName = "Ollama-OpenAI-Server-$port"
    
    # Remove existing rule (idempotent)
    Remove-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
    
    # Add new rule
    New-NetFirewallRule `
        -DisplayName $ruleName `
        -Direction Inbound `
        -LocalPort $port `
        -Protocol TCP `
        -Action Allow `
        -Profile Private,Public `
        -Description "Allow inbound for private LLM server" `
        -Enabled True
    
    Write-Host "✅ Opened port $port" -ForegroundColor Green
}

Write-Host "🎉 Firewall configured. Test with: Test-NetConnection -Port 8000" -ForegroundColor Green

powershell -ExecutionPolicy Bypass -File scripts/setup-firewall.ps1