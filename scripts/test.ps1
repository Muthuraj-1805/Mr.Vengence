param([switch]$UseDockerProxy, [switch]$VerifyRestore)
. "$PSScriptRoot/common.ps1"

$project = 'alter-phase1-test-' + [guid]::NewGuid().ToString('N').Substring(0, 10)
$composeFiles = @(
    '--project-name', $project, '--project-directory', $script:ProjectRoot,
    '--env-file', (Join-Path $script:ProjectRoot '.env'),
    '-f', (Join-Path $script:ProjectRoot 'compose.yaml'),
    '-f', (Join-Path $script:ProjectRoot 'compose.dev.yaml'),
    '-f', (Join-Path $script:ProjectRoot 'compose.test.yaml'),
    '--profile', 'testing'
)
function Invoke-TestCompose { Invoke-Docker compose @composeFiles @args }

$previousPassword = $env:POSTGRES_PASSWORD
$previousSecret = $env:ALTER_BOOTSTRAP_SECRET
$previousUser = $env:POSTGRES_USER
$env:POSTGRES_PASSWORD = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:ALTER_BOOTSTRAP_SECRET = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:POSTGRES_USER = 'alter_test'

try {
    $buildArgs = @()
    if ($UseDockerProxy) {
        $buildArgs = @(Get-AlterDockerProxyBuildArgs)
    }
    Invoke-TestCompose config --quiet
    Invoke-TestCompose build @buildArgs api web e2e
    Invoke-TestCompose up -d --wait db redis
    Invoke-TestCompose run --rm --no-deps api alembic upgrade head
    if ($VerifyRestore) {
        Invoke-TestCompose run --rm --no-deps api alembic downgrade 0001_pgvector
        Invoke-TestCompose run --rm --no-deps api alembic upgrade head
        Invoke-TestCompose run --rm --no-deps api alembic check
    }
    Invoke-TestCompose up -d --wait api worker web
    Invoke-TestCompose exec -T api pytest -p no:cacheprovider -q
    Invoke-TestCompose exec -T web pnpm test
    Invoke-TestCompose run --rm --no-deps e2e
    if ($VerifyRestore) {
        Invoke-TestCompose cp (Join-Path $script:ProjectRoot 'scripts/verify_restore.sh') db:/tmp/verify_restore.sh
        Invoke-TestCompose exec -T --user postgres db sh -e /tmp/verify_restore.sh
    }
} finally {
    try {
        Invoke-TestCompose down --remove-orphans
        $testImage = "${project}-e2e:latest"
        if (Invoke-Docker image ls -q $testImage) {
            Invoke-Docker image rm $testImage
        }
    } finally {
        $env:POSTGRES_PASSWORD = $previousPassword
        $env:ALTER_BOOTSTRAP_SECRET = $previousSecret
        $env:POSTGRES_USER = $previousUser
    }
}
