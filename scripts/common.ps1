$ErrorActionPreference = 'Stop'
$script:ProjectRoot = Split-Path -Parent $PSScriptRoot

function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) {
        throw "Docker failed with exit code $LASTEXITCODE. See the output above."
    }
}

function Invoke-Compose {
    Invoke-Docker compose --project-directory $script:ProjectRoot --env-file (Join-Path $script:ProjectRoot '.env') -f (Join-Path $script:ProjectRoot 'compose.yaml') -f (Join-Path $script:ProjectRoot 'compose.dev.yaml') --profile development @args
}

function Get-AlterDockerProxyBuildArgs {
    $proxyConfig = [ordered]@{
        HTTP_PROXY = Invoke-Docker info --format '{{.HTTPProxy}}'
        HTTPS_PROXY = Invoke-Docker info --format '{{.HTTPSProxy}}'
    }
    foreach ($proxyName in $proxyConfig.Keys) {
        $proxyAddress = $proxyConfig[$proxyName]
        if (-not $proxyAddress) {
            throw "Docker did not report a configured $proxyName."
        }
        if ($proxyAddress -notmatch '^https?://') {
            $proxyAddress = "http://$proxyAddress"
        }
        '--build-arg'
        "$proxyName=$proxyAddress"
        '--build-arg'
        "$($proxyName.ToLowerInvariant())=$proxyAddress"
    }
}

function Start-Alter {
    Invoke-Compose up -d --wait --wait-timeout 120 db redis
    Invoke-Compose run --rm --no-deps api alembic upgrade head
    Invoke-Compose up -d --wait --wait-timeout 180 api worker scheduler web dev
    Write-Host 'Dashboard http://127.0.0.1:3000'
    Write-Host 'API http://127.0.0.1:8000/docs'
}
