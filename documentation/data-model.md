# Data Model

## `users`

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `email` | Text | `unique`, `not null` — the login identifier |
| `hashed_password` | Text | `not null` |
| `pseudo` | Text | nullable — display name/nickname, settable at signup and changeable via `PATCH /api/auth/me` |
| `language` | Text | nullable — `"en"` or `"fr"`, changeable via `PATCH /api/auth/me/language`; treated as `"fr"` when unset |
| `created_at` | Timestamp (tz) | defaults to `now()` |

The only source of truth for credentials — and now also for `pseudo`/`language` — across the whole `alanbignon.com` ecosystem. Registration is not public — `POST /api/auth/register` requires an `X-Register-Secret` header matching the `REGISTER_SECRET` env var, so new accounts are created by the operator (Alan), not self-service sign-up.

`pseudo` and `language` are canonical here: `pokemon_cards` and `workout` each keep their own local `pseudo`/`language` columns on their `users` shadow row, but they are populated read-only from the `X-User-Pseudo`/`X-User-Language` headers this service forwards via `/internal/validate` — those apps no longer offer their own pseudo-editing UI, and `workout`'s language toggle now writes back here instead of only changing local state.

## `revoked_tokens`

| Column | Type | Notes |
|---|---|---|
| `id` | Integer, PK | |
| `jti` | Text | `unique`, `not null` — the JWT ID being revoked |
| `expires_at` | Timestamp (tz) | `not null` — when the row can be safely garbage-collected (matches the token's own expiry) |

Populated on logout (`POST /api/auth/logout` revokes both the access and refresh token's `jti`). `GET /internal/validate` checks this table before honoring an otherwise-valid JWT, so a logged-out token can't be replayed until it expires naturally.

## Business Rules

- Tokens carry `TOKEN_AUDIENCE` / `TOKEN_ISSUER` claims, validated on every decode — a token minted by a differently-configured deployment (e.g. local dev vs. prod) is rejected even if signed with a key that happens to verify.
- Cookies (`auth_token`, `refresh_token`, `csrf_token`) are scoped `Domain=.alanbignon.com` so they're shared across all subdomains (`cards.`, `media.`, `auth.`, and bare `alanbignon.com`) without any cross-service token-sharing code.
- `csrf_token` is the only non-httponly cookie; it exists purely for the frontend to read and echo back in a header (double-submit pattern) on state-changing requests.
- Each consuming app (pokemon_cards, workout, media) keeps its own local `users` row keyed by the same `id` this service issues, purely as an FK target for that app's own tables (decks, workouts, etc.) — this service does not know those tables exist.
- `pseudo` is optional at signup and may be `null`; consumers should fall back to `email` for display when it's unset (see `HomeComponent.displayName` in the frontend, and the equivalent fallback in pokemon_cards/workout/media).
- `language` is only ever `"en"` or `"fr"` — validated by `PATCH /api/auth/me/language`'s Pydantic schema (`Literal["en", "fr"]`), rejecting anything else with a 422. It may be `null` (never set); consumers treat `null`/missing the same as `"fr"`.
