<#
.SYNOPSIS  Joins the self-hosted n8n container to the qualifier network so it can call http://lead-app:8096.
#>
[CmdletBinding()]
param(
    [string]$N8nContainer = 'n8n',
    [string]$Network = 'lead-qualifier_lead_internal_net',
    [switch]$Disconnect
)
. "$PSScriptRoot\common.ps1"
if ((Get-ContainerState $N8nContainer) -eq 'missing') { Write-Error "Container '$N8nContainer' was not found. Start Project 1 (self-hosted n8n) first." }
$nets = @((Invoke-Docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' $N8nContainer).Trim() -split '\s+' | Where-Object { $_ })
if ($Disconnect) {
    if ($nets -contains $Network) { Invoke-Docker network disconnect $Network $N8nContainer | Out-Null; Write-Host "Disconnected $N8nContainer from $Network" }
    else { Write-Host 'Not connected.' }
    exit 0
}
if ($nets -contains $Network) { Write-Host "$N8nContainer is already on $Network" }
else {
    Invoke-Docker network connect $Network $N8nContainer
    if ($LASTEXITCODE -ne 0) { Write-Error "Could not join $Network. Is the qualifier stack running?" }
    Write-Host "Connected $N8nContainer to $Network"
}
$out = Invoke-Docker exec $N8nContainer wget -qO- -T 10 http://lead-app:8096/livez 2>&1 | Out-String
if ($LASTEXITCODE -eq 0 -and $out -match '"status":\s*"ok"') { Write-Host "[PASS] n8n -> http://lead-app:8096/livez $($out.Trim())"; exit 0 }
Write-Host "[FAIL] n8n cannot reach lead-app: $out"
exit 1
