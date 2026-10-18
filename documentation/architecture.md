# Architecture

## Overview

Shared login/session service for everything on `alanbignon.com`. It's the single place that owns user credentials and issues sessions — `pokemon_cards`, `workout` and `media` don't implement their own login; they trust headers that `vps-edge` injects after subrequesting this service. See `pokemon_cards/documentation/decisions.md` ("Authentication") and `workout`'s equivalent for how each app consumes it, and `vps-edge/documentation/ecosystem.md` for the cross-repo picture.

## Folder Structure

```
auth-service/
├── docker-compose.yml          # Dev: postgres + backend + frontend
├── docker-compose.prod.yml     # Prod: no host ports published, joins external edge_net
├── backend/
│   ├── Dockerfile
│   ├── main.py                 # FastAPI app entry point: CORS, rate-limit middleware, mounts routers
│   ├── database.py             # PostgreSQL connection, session management
│   ├── models.py                # SQLAlchemy ORM models: User, RevokedToken
│   ├── schemas.py               # Pydantic request/response schemas
│   ├── limiter.py                # SlowAPI limiter instance shared by routers
│   ├── alembic.ini / alembic/   # Migrations (DATABASE_URL read at runtime, same pattern as pokemon_cards)
│   └── routers/
│       ├── auth.py             # Public-facing: register/login/refresh/me/logout
│       └── internal.py         # /internal/validate — the endpoint vps-edge's auth_request calls
└── frontend/                    # Angular login/sign-up UI (auth.alanbignon.com)
    └── src/app/
        ├── auth.service.ts
        ├── login/
        ├── signup/
        └── home/                # Smart root ('/'): inline login when logged out, else identity + pseudo editor + app links (cards / workout / media) when no ?redirect= was given
```

## Request Flow

1. A request to `cards.alanbignon.com/api/...` (or `alanbignon.com/api/...` for `workout`, `media.alanbignon.com/api/...` for `media`) hits `vps-edge`'s nginx.
2. nginx's `auth_request` directive subrequests this service's `GET /internal/validate`, forwarding the original cookies and an `X-Original-Method` header (subrequests are always GET, so this lets `/internal/validate` apply CSRF checks as if it were the real method).
3. Valid session → 204 with `X-User-Id` / `X-User-Email` / `X-User-Pseudo` / `X-User-Language` headers, which nginx copies onto the real upstream request via `auth_request_set`. Invalid → 401/403 returned directly; the app backend is never reached.
4. The app backend (pokemon_cards, workout, media) reads `X-User-Id`/`X-User-Email`/`X-User-Pseudo`/`X-User-Language` off the request — it has no JWT/CSRF code of its own, and treats `pseudo`/`language` as read-only (this service is canonical).
5. Browser-side, each app's Angular `auth.interceptor.ts` calls this service's own public endpoints directly (cross-origin, `auth.alanbignon.com`) for login, logout, and silent token refresh on a 401.

## Data Persistence

- PostgreSQL 16, one `users` table (email + hashed password + pseudo) and one `revoked_tokens` table (JWT `jti` blocklist for logout/revocation) — see `data-model.md`.
- No per-app data lives here. Each app keeps its own local `users` shadow row (id/email/pseudo, for FK targets and display) — this service is the only source of truth for credentials and pseudo.

## Ports & Networking

| Environment | Backend | Frontend | Postgres | Notes |
|---|---|---|---|---|
| Dev | `localhost:8100` → 8000 | `localhost:4300` → 4200 | `localhost:5433` | Ports offset from pokemon_cards/workout to avoid collisions when all three run locally at once |
| Prod | no host port | no host port | no host port | Both containers join `vps-edge`'s external `edge_net` network as `auth-service-backend` / `auth-service-frontend`; reached only via `vps-edge`'s nginx |
