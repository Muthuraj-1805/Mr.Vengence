# Session management

After sign-in, the API issues an opaque 256-bit random token in a host-only HTTP-only SameSite Strict cookie. PostgreSQL stores its SHA-256 digest and timestamps. A successful sign-in replaces any session supplied by that browser. The default absolute lifetime is 24 hours. The owner can set an idle limit from 5 through 240 minutes, with a 30-minute default.

The Next.js gateway forwards the cookie and same-origin request to FastAPI. Backend authorization checks the owner, token, absolute expiry and idle expiry before each protected request. The gateway forwards set-cookie and sends no-store responses. Read operations refresh session activity. Sign-out, revocation and password changes remove session rows. Password changes and local recovery revoke every session.

The session introspection endpoint returns a session-bound CSRF value. Mutations check this value and the exact configured browser origin. Initial setup and sign-in check the origin. Browser code keeps authentication state in memory and lets the cookie carry the token. HTTPS deployments use Secure cookies. Loopback development uses HTTP with a non-Secure cookie. The supplied production-mode configuration needs a loopback HTTPS termination layer and the matching `ALTER_WEB_ORIGIN` for browser sign-in.

Revocation and timeout enforcement depend on PostgreSQL availability. The single-owner rate limit is global to the installation and temporarily blocks all attempts after a burst. Sessions are capped by absolute expiry, and later sign-ins remove expired records. Audit writes retain up to 5,000 events and remove events older than 90 days. Reads filter expired audit events even when there are no new writes.

