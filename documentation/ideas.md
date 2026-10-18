# Future Possibilities

- Password reset flow (currently: none — a forgotten password means the operator manually updates `hashed_password` in the DB).
- Scheduled cleanup job for `revoked_tokens` rows past their `expires_at` (table currently only grows).
- Multi-factor auth, if this ever needs to be more than single-operator use.
- OAuth/social login, if a non-operator user ever needs an account.
- Audit log of login/logout events per user, if session history becomes useful for debugging "why am I logged out" reports.
