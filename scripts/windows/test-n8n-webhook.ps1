<#
.SYNOPSIS  Posts four leads through the self-hosted n8n webhook and checks tier, CRM action, and Slack.
#>
[CmdletBinding()]
param([string]$N8n = 'https://localhost:8443')
. "$PSScriptRoot\common.ps1"
$evidence = Join-Path $script:ProjectRoot 'test-evidence'
New-Item -ItemType Directory -Force -Path $evidence | Out-Null
$lines = New-Object System.Collections.Generic.List[string]
function Add-Line([string]$Text) { $lines.Add($Text); Write-Host $Text }

# Clear the local CRM so the first hot lead is a create, then the repeat is an update.
$reset = Invoke-Http -Method POST -Url 'http://127.0.0.1:8096/api/reset' -JsonBody @{} -TimeoutSec 20
Add-Line "reset HTTP $($reset.Code)"

$cases = @(
    @{ Name = 'hot Maria'; Body = @{ name = 'Maria Santos'; email = 'maria.santos@northwind.io'; company = 'Northwind Logistics'; role = 'VP Operations'; budget_usd = 40000; timeline = 'this month'; need = 'We need n8n workflows to route inbound leads into HubSpot and Slack.'; source = 'referral'; score_mode = 'rubric' }; Tier = 'hot'; Score = 100; Slack = $true },
    @{ Name = 'warm Jon'; Body = @{ name = 'Jon Reyes'; email = 'jon.reyes@gmail.com'; company = ''; role = 'Marketing Manager'; budget_usd = 5000; timeline = 'this quarter'; need = 'Looking for a CRM automation tool for our small team.'; source = 'webinar'; score_mode = 'rubric' }; Tier = 'warm'; Score = 63; Slack = $true },
    @{ Name = 'cold Alex'; Body = @{ name = 'Alex Student'; email = 'alex.student@gmail.com'; company = ''; role = 'student'; budget_usd = 0; timeline = 'someday'; need = 'homework help for my class project'; source = 'unknown'; score_mode = 'rubric' }; Tier = 'cold'; Score = 0; Slack = $false },
    @{ Name = 'invalid email'; Body = @{ name = 'Ana'; email = 'not-an-email'; score_mode = 'rubric' }; Tier = 'invalid'; Score = $null; Slack = $false }
)
$passed = 0
$url = "$N8n/webhook/lead-qualify"
foreach ($case in $cases) {
    $hit = $null
    for ($try = 1; $try -le 5; $try++) {
        $hit = Invoke-Http -Method POST -Url $url -JsonBody $case.Body -TimeoutSec 180 -Insecure
        if ($hit.Code -ne 0 -and $hit.Code -ne 404) { break }
        Start-Sleep -Seconds 3
    }
    $json = $hit.Json
    $ok = $false
    $detail = "HTTP $($hit.Code) $($hit.Ms) ms"
    if ($case.Tier -eq 'invalid') {
        $ok = ($hit.Code -eq 422 -and $json.status -eq 'invalid')
    } else {
        $slackPosted = $false
        if ($json -and $json.slack) { $slackPosted = [bool]$json.slack.posted }
        $ok = ($hit.Code -eq 200 -and $json.status -eq 'routed' -and $json.tier -eq $case.Tier -and [int]$json.score -eq [int]$case.Score -and $json.hubspot.ok -eq $true -and $slackPosted -eq $case.Slack)
        $detail = "$detail tier=$($json.tier) score=$($json.score) hubspot=$($json.hubspot.action) slack=$slackPosted"
    }
    if ($ok) { $passed++ }
    Add-Line ("  [" + $(if ($ok) { 'PASS' } else { 'FAIL' }) + "] $($case.Name)  ($detail)")
}

# Second post of Maria must update, not create another contact.
$again = Invoke-Http -Method POST -Url $url -JsonBody $cases[0].Body -TimeoutSec 60 -Insecure
$dupOk = ($again.Code -eq 200 -and $again.Json.hubspot.action -eq 'updated')
if ($dupOk) { $passed++ }
Add-Line ("  [" + $(if ($dupOk) { 'PASS' } else { 'FAIL' }) + "] duplicate Maria updates the contact  (HTTP $($again.Code) action=$($again.Json.hubspot.action))")

$total = $cases.Count + 1
Add-Line "== RESULT: $passed/$total passed =="
$out = Join-Path $evidence 'n8n-live.txt'
[System.IO.File]::WriteAllText($out, ($lines -join "`n") + "`n", (New-Object System.Text.UTF8Encoding($false)))
if ($passed -ne $total) { exit 1 }
exit 0
