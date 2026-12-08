set -eu
test "$POSTGRES_DB" = alter_phase1_test
test "$POSTGRES_USER" = alter_test
restore_db=alter_phase1_restore
backup=$(mktemp)
trap 'rm -f "$backup"; dropdb --if-exists -U "$POSTGRES_USER" "$restore_db"' EXIT

pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-privileges -f "$backup"
createdb -U "$POSTGRES_USER" "$restore_db"
pg_restore -U "$POSTGRES_USER" -d "$restore_db" --single-transaction --exit-on-error --no-owner --no-privileges "$backup"

query() {
    psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$restore_db" -c "$1"
}
test "$(query 'SELECT version_num FROM alembic_version')" = 0002_owner_auth
test "$(query "SELECT extversion FROM pg_extension WHERE extname = 'vector'")" = 0.8.1
test "$(query 'SELECT count(*) FROM owners')" = 1
test "$(query "SELECT display_name FROM owners WHERE username = 'owner'")" = 'Updated Owner'
test "$(query "SELECT preferences->>'theme' FROM application_settings")" = contrast
test "$(query "SELECT count(*) > 0 FROM audit_logs WHERE event_type = 'password.changed'")" = t
test "$(query 'SELECT count(*) FROM owner_profiles')" = 1
test "$(query 'SELECT count(*) FROM auth_sessions')" = 0
printf '%s\n' 'Isolated restore verified: revisions, pgvector, owner, profile, settings, sessions and audit records.'

