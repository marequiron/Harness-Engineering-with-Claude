<!-- extends: ../../CLAUDE.md -->
# apps/api

## Scope
Owns the HTTP API, background workers and persistence. Request handlers live in
`src/handlers`; shared request/response types come from `packages/shared`.

## Conventions
- Every handler returns a typed result, never a bare thrown string.
- Database access goes through `src/db`.
- New endpoints need a handler test beside the handler.
