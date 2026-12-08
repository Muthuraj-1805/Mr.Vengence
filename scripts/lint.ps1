. "$PSScriptRoot/common.ps1"
Invoke-Compose exec -T api ruff check --no-cache app migrations tests
Invoke-Compose exec -T web pnpm lint
Invoke-Compose run --rm --no-deps web sh -ec 'pnpm exec next typegen && pnpm typecheck'
Invoke-Compose exec -T web pnpm format:check
