param([string]$Path)
. "$PSScriptRoot/common.ps1"
if (-not $Path) {
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmssfff')
    $Path = Join-Path $script:ProjectRoot "data/backups/alter-$stamp.dump"
}
$fullPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
if (Test-Path -LiteralPath $fullPath) { throw "Backup already exists at $fullPath" }
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($fullPath)) | Out-Null
$nonce = [guid]::NewGuid().ToString('N')
$remote = "/tmp/alter-$nonce.dump"
$temporary = "$fullPath.$nonce.partial"
try {
    Invoke-Compose exec -T --user postgres db sh -efc 'umask 077; IFS=; pg_dump --format=custom --no-owner --no-privileges -U $POSTGRES_USER -d $POSTGRES_DB -f $1; pg_restore --list $1 >/dev/null' sh $remote
    Invoke-Compose cp "db:$remote" $temporary
    [IO.File]::Move($temporary, $fullPath)
    Write-Host "Database backup saved to $fullPath"
} finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
    Invoke-Compose exec -T --user postgres db rm -f $remote
}
