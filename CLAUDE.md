# auth-service

## Documentation Rule

**Always keep the `documentation/` files in sync with any change made to this project.** When you add, change, or remove an endpoint, DB column, business rule, or tech choice, update the relevant file before considering the task done:

| What changed | Doc file(s) to update |
|---|---|
| Folder structure, request flow, ports/networking | `documentation/architecture.md` |
| DB tables, columns, business rules | `documentation/data-model.md` |
| Tech stack or library choice | `documentation/decisions.md` |
| User-facing/consumer-facing behavior (endpoints) | `documentation/features.md` |
| Future possibilities | `documentation/ideas.md` |

This service is a dependency of `pokemon_cards`, `workout` and `media` — if a change affects how they integrate (e.g. a header contract, cookie scope, or endpoint shape), also check whether `vps-edge/documentation/ecosystem.md` needs updating.

## Python Tooling Rule

**Always use `uv` for all Python commands inside `backend/`** — `uv run`, `uv add`, `uv sync`, instead of `pip`/`python` directly.
