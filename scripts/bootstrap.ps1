param([switch]$UseDockerProxy)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/common.ps1"
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker Desktop is required. Start it in Linux container mode.'
}
Invoke-Docker info --format '{{.OSType}}/{{.Architecture}}'
Invoke-Docker compose version

function New-LocalSecret {
    $bytes = New-Object byte[] 32
    $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($bytes) } finally { $generator.Dispose() }
    return [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
}

$envPath = Join-Path $script:ProjectRoot '.env'
if (-not (Test-Path -LiteralPath $envPath)) {
    $example = [IO.File]::ReadAllText((Join-Path $script:ProjectRoot '.env.example'))
    $contents = $example -replace '(?m)^POSTGRES_PASSWORD=\r?$', "POSTGRES_PASSWORD=$(New-LocalSecret)"
    $contents = $contents -replace '(?m)^ALTER_SESSION_SECRET=\r?$', "ALTER_SESSION_SECRET=$(New-LocalSecret)"
    $stream = [IO.File]::Open($envPath, [IO.FileMode]::CreateNew)
    $writer = [IO.StreamWriter]::new($stream)
    try { $writer.Write($contents) } finally { $writer.Dispose() }
}

if (-not (Select-String -LiteralPath $envPath -Quiet -Pattern '^ALTER_BOOTSTRAP_SECRET=.+$')) {
    $contents = [IO.File]::ReadAllText($envPath).TrimEnd()
    $contents = $contents -replace '(?m)^ALTER_BOOTSTRAP_SECRET=\r?\n?', ''
    [IO.File]::WriteAllText($envPath, "$contents`nALTER_BOOTSTRAP_SECRET=$(New-LocalSecret)`n")
}

Invoke-Compose config --quiet
$buildArgs = @()
if ($UseDockerProxy) {
    $buildArgs = @(Get-AlterDockerProxyBuildArgs)
}
Invoke-Compose build @buildArgs api web dev
Start-Alter
