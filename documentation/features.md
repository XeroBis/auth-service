# Features

## Login

- `POST /api/auth/login` — email + password, sets `auth_token`, `refresh_token`, `csrf_token` cookies on success. Rate-limited 10/minute.
- Frontend login page lives at `auth.alanbignon.com` (this service's own Angular app); each consuming app's `auth.guard.ts` redirects unauthenticated users here with a `?redirect=` back-link.
- After a successful login, if the URL carried a valid `?redirect=` back-link (host `alanbignon.com` or a `*.alanbignon.com` subdomain), the browser is sent straight there. Otherwise (e.g. the user logged in directly at `auth.alanbignon.com` with no back-link) they land on `/`, the home/dashboard page (see "Home page" below).
- `/` is a "smart" root: it calls `GET /api/auth/me` on load. If the session isn't valid, it renders the login form inline (same `LoginComponent` used at `/login`) without changing the URL. Any unknown path (e.g. an old bookmark to `/apps`) redirects to `/` via a wildcard route.

## Home page (`/`)

- Shown once `GET /api/auth/me` succeeds. Displays "Signed in as {pseudo or email}" and a "Change pseudo" control that calls `PATCH /api/auth/me` inline (no page reload).
- A language picker (Français / English) next to the pseudo control calls `PATCH /api/auth/me/language` inline, no page reload.
- Lists the consumer apps to jump to: `cards.alanbignon.com` (Pokemon Cards), `alanbignon.com` (Workout) and `media.alanbignon.com` (Media).
- Has a "Log out" button that calls `POST /api/auth/logout` (reading the `csrf_token` cookie for the CSRF header); on success the same page falls back to showing the inline login form.

## Session refresh

- `POST /api/auth/refresh` — rotates the refresh token, requires the CSRF header to match the `csrf_token` cookie. Rate-limited 30/minute.
- Each app's `auth.interceptor.ts` calls this automatically on a 401 and retries the original request once before giving up and redirecting to login.

## Current-user lookup, pseudo, and language

- `GET /api/auth/me` — returns `{id, email, pseudo, language}` for the session's cookies. Rate-limited 60/minute. Used by app frontends to display "logged in as" state without decoding the JWT client-side.
- `PATCH /api/auth/me` — body `{pseudo}`, requires a valid session and CSRF header match (same double-submit rule as other state-changing endpoints), updates and returns the current user's `pseudo`. Rate-limited 30/minute.
- `PATCH /api/auth/me/language` — body `{language}` (`"en"` or `"fr"`, else 422), same session/CSRF requirements, updates and returns the current user's `language`. Rate-limited 30/minute.

## Logout

- `POST /api/auth/logout` — requires CSRF match, revokes both the access and refresh token's `jti` (see `revoked_tokens` in `data-model.md`), clears cookies. Rate-limited 20/minute.

## Registration (operator-only)

- `POST /api/auth/register` — creates a `users` row, accepting an optional `pseudo` alongside `email`/`password`. Gated by an `X-Register-Secret` header matching the `REGISTER_SECRET` env var; not exposed to the public in practice. Rate-limited 20/hour.
- A sign-up page exists in the frontend (`signup/`) for the operator's own use, with an optional "Pseudo" field.

## Internal validation (machine-to-machine, not user-facing)

- `GET /internal/validate` — the endpoint `vps-edge`'s nginx `auth_request` subrequests on every proxied API call to `pokemon_cards`, `workout` or `media`. Returns 204 + `X-User-Id`/`X-User-Email`/`X-User-Pseudo`/`X-User-Language` headers on a valid, non-revoked session (`X-User-Pseudo` is an empty string when unset, `X-User-Language` defaults to `"fr"` when unset); 401 otherwise. Not reachable from outside `edge_net` in production.
