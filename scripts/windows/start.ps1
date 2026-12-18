<#
.SYNOPSIS  Builds and starts the qualifier. Waits until lead-app is healthy.
           The Ollama model pull continues in lead-ollama-init after the app is up.
#>
[CmdletBinding()]
param([int]$TimeoutMinutes = 20)
. "$PSScriptRoot\common.ps1"
Set-Location $script:ProjectRoot
if (-not (Test-Path (Join-Path $script:ProjectRoot '.env'))) { & "$PSScriptRoot\setup.ps1" }
Write-Step "docker compose up"
Invoke-Docker compose up -d --build
if ($LASTEXITCODE -ne 0) { Write-Error "docker compose up failed" }
$deadline = (Get-Date).AddMinutes($TimeoutMinutes)
do {
    Start-Sleep -Seconds 4
    $state = Get-ContainerState 'lead-app'
    Write-Host "lead-app: $state"
    if ($state -match 'running/healthy') {
        Write-Host "Open http://localhost:8096"
        Write-Host "Model pull (hybrid scoring): docker compose logs -f lead-ollama-init"
        exit 0
    }
} while ((Get-Date) -lt $deadline)
Write-Error "lead-app did not become healthy (last state: $state). See: docker compose logs lead-app"
