# API

`GET /health` reports liveness. `GET /ready` reports independent database and Redis checks and returns HTTP 503 on dependency failure. `GET /api/v1/system/info` exposes name, version, environment, services, phase and development mode.

## Phase 1 endpoints

All paths below use `/api/v1`. Browser calls use the same-origin `/api/owner` prefix. The API returns stable HTTP errors with redacted field and error codes on validation failures. Authenticated mutations require both the configured origin and the `X-CSRF-Token` from `GET /auth/me`. Invalid or expired sessions return 401.

| Method | Path | Behaviour |
| --- | --- | --- |
| GET | /setup/status | First-run status |
| POST | /setup/owner | Bootstrap-authorized setup, returns 409 once closed |
| POST | /auth/login | Generic failure, Redis rate limiting, session cookie on success |
| POST | /auth/logout | Revoke the current session |
| POST | /auth/logout-all | Revoke all sessions, or all other sessions with `keep_current=true` |
| GET | /auth/me | Owner metadata, current session and CSRF value |
| POST | /auth/change-password | Verify current password and revoke all sessions |
| GET | /auth/sessions | List live sessions |
| DELETE | /auth/sessions/{session_id} | Revoke a named session |
| GET, PATCH | /profile | Read or update owner profile |
| GET, PATCH | /settings | Read or update owner-editable settings |
| GET | /activity | Paginated audit events with `page`, `size` and `has_more` |
| GET | /system/monitor | Authenticated worker availability and uptime |

