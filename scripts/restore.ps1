param([Parameter(Mandatory)][string]$Path, [switch]$ConfirmReplace)
. "$PSScriptRoot/common.ps1"
$fullPath = (Resolve-Path -LiteralPath $Path).ProviderPath
if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) { throw 'Provide a PostgreSQL custom-format backup file.' }
if (-not $ConfirmReplace) {
    if ((Read-Host 'Type RESTORE to replace the existing ALTER database objects') -cne 'RESTORE') {
        throw 'Restore cancelled.'
    }
}
$remote = "/tmp/alter-$([guid]::NewGuid().ToString('N')).dump"
try {
    Invoke-Compose cp $fullPath "db:$remote"
    Invoke-Compose exec -T db chmod 0640 $remote
    Invoke-Compose exec -T db chgrp postgres $remote
    Invoke-Compose exec -T --user postgres db pg_restore --list $remote | Out-Null
    Invoke-Compose stop web api worker scheduler
    try {
        Invoke-Compose exec -T --user postgres db sh -efc 'IFS=; pg_restore --clean --if-exists --single-transaction --exit-on-error --no-owner --no-privileges -U $POSTGRES_USER -d $POSTGRES_DB $1' sh $remote
    } finally {
        Start-Alter
    }
} finally {
    Invoke-Compose exec -T db rm -f $remote
}
