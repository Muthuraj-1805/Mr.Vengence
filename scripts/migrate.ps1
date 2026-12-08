. "$PSScriptRoot/common.ps1"
Invoke-Compose up -d --wait --wait-timeout 120 db redis
Invoke-Compose run --rm --no-deps api alembic upgrade head
