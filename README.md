# auth-service

Shared login/session service for everything on `alanbignon.com`. Issues and
verifies the JWT cookies (`auth_token`, `refresh_token`, `csrf_token`) that
`pokemon_cards` and `workout` used to each implement independently.

- `POST /api/auth/register` / `login` / `refresh` / `logout`, `GET /api/auth/me`
  — same shape as the auth system this was ported from.
- `GET /internal/validate` — not for browsers. This is the target of
  `vps-edge`'s `auth_request` directive: it checks the request's cookies and
  returns 204 + `X-User-Id`/`X-User-Email` headers (valid session) or 401
  (not logged in), so vps-edge can gate `/api/` on both apps without either
  app's backend doing any JWT verification itself.
- `frontend/` is the login (and sign-up) page, served at `auth.alanbignon.com`.
  On successful login it redirects to the `?redirect=` query param if it
  points at an `*.alanbignon.com` HTTPS URL, otherwise to
  `https://alanbignon.com/`.

## Dev

```
cp .env.template .env   # fill in SECRET_KEY / REGISTER_SECRET
docker compose up
```

Backend on `localhost:8100`, login page on `localhost:4300`, Postgres on
`localhost:5433` (offset from `pokemon_cards`/`workout`'s `5432` so all three
can run locally at once).

## Prod

Deployed the same way as `pokemon_cards`/`workout`: its own independent
Compose stack (`docker-compose.prod.yml`), joining `vps-edge`'s external
`edge_net` network so the edge proxy can reach `auth-service-backend` (for
`/internal/validate` and `auth.alanbignon.com`'s own `/api/auth/...` calls)
and `auth-service-frontend` (the login page itself).

See `pokemon_cards/documentation/decisions.md`'s "Authentication" entry for
why this exists instead of each app running its own login.
