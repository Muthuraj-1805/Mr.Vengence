param([switch]$Follow, [string[]]$Service)
. "$PSScriptRoot/common.ps1"
$flags = @('--tail', '100')
if ($Follow) { $flags += '--follow' }
Invoke-Compose logs @flags @Service
