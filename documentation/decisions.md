# Decisions & Technology Choices

## A separate, shared service rather than per-app auth

**Chosen over:** each app (`pokemon_cards`, `workout`) implementing and maintaining its own JWT/login code

- Originally each app had its own `users` table, its own `auth.py`/`routers/auth.py`, and its own login UI — adding a second app meant hand-copying that code and keeping both copies in sync on every fix.
- Centralizing it means one codebase to patch for auth bugs, one place to add a new app's login (just add its domain to `CORS_ORIGINS` and a `vps-edge` server block), and one login session shared across `cards.alanbignon.com`, `media.alanbignon.com` and `alanbignon.com` (cookies scoped to `.alanbignon.com`).
- Tradeoff: this service is now a single point of failure for every app's login — if it's down, no app can authenticate new sessions. Accepted since it's a small, low-churn service compared to the apps it serves.

## Backend: FastAPI + `python-jose` for JWT

**Chosen over:** Flask/Django, session-based auth (server-side session store)

- Matches the stack of the apps it serves (`pokemon_cards`, `workout` are both FastAPI) — one less framework to context-switch between.
- JWT (rather than server-side sessions) means `vps-edge`'s `auth_request` subrequest is a pure, stateless verify-and-decode — no shared session store needed between this service and nginx.
- Revocation (logout, forced sign-out) is handled by a `revoked_tokens` blocklist table rather than making tokens itself stateful — keeps normal-path validation fast (just a signature/claims check) with a DB lookup only mattering for the revoked case.

## Database: PostgreSQL (own instance, not shared with app DBs)

**Chosen over:** sharing a Postgres instance/schema with `pokemon_cards` or `workout`

- Keeps this service's schema (`users`, `revoked_tokens`) fully decoupled from any single app's schema — an app's DB can be wiped/restored/migrated without touching credentials.
- Runs on its own dev port (`localhost:5433`) offset from the other two apps' `5432` so all three stacks can run locally simultaneously.

## Session transport: httponly JWT cookies + CSRF double-submit

**Chosen over:** `Authorization: Bearer` header (localStorage token)

- Cookies scoped to `.alanbignon.com` let a login on one app (e.g. `workout`) carry over to another (`pokemon_cards`) without an explicit SSO redirect flow.
- httponly access/refresh cookies aren't readable by JS, which rules out XSS-based token theft; the tradeoff is needing a separate, deliberately-non-httponly `csrf_token` cookie plus a matching header on state-changing requests to prevent CSRF, which `auth.interceptor.ts` in each app's frontend handles automatically.

## Enforcement point: `vps-edge`'s `auth_request`, not each app's backend

**Chosen over:** each app backend calling this service's `/internal/validate` itself over HTTP

- Nginx's `auth_request` directive rejects unauthenticated requests before they ever reach an app's backend process — one less thing each app's backend needs to implement or get wrong.
- The `X-Original-Method` header works around `auth_request` subrequests always being GET, letting `/internal/validate` still apply CSRF checks correctly for the real request's method.
- Tradeoff: this pattern is nginx-specific — moving off `vps-edge`'s nginx-based routing would mean re-implementing the auth-gate logic in whatever replaces it.

## Registration: operator-gated, not public sign-up

**Chosen over:** open self-service registration

- This ecosystem has exactly one real user (Alan) across all apps; `POST /api/auth/register` requires a secret header (`REGISTER_SECRET`) known only to the operator, so the sign-up frontend page exists but isn't practically reachable by the public internet.
