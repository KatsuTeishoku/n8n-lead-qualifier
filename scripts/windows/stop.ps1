<#
.SYNOPSIS  Stops the qualifier. -Down removes containers. -Purge also deletes the database and the model volume.
#>
[CmdletBinding()]
param([switch]$Down, [switch]$Purge)
. "$PSScriptRoot\common.ps1"
Set-Location $script:ProjectRoot
if ($Purge) { Invoke-Docker compose down -v; exit $LASTEXITCODE }
if ($Down) { Invoke-Docker compose down; exit $LASTEXITCODE }
Invoke-Docker compose stop
exit $LASTEXITCODE
