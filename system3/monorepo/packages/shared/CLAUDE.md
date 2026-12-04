<!-- extends: ../../CLAUDE.md -->
# packages/shared

## Scope
Owns cross-package types and pure helpers. Nothing here may import from
`apps/*` or `packages/ui`.

## Conventions
- Keep every export free of side effects.
- A type used by two or more surfaces belongs here.
- Changes are public API changes; note them in the pull request.
