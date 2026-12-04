<!-- extends: ../../CLAUDE.md -->
# packages/ui

## Scope
Owns the shared design-system components used by `apps/web` and other surfaces.
Changes here affect every consumer, so treat them as public API changes.

## Conventions
- Export new components from `src/index.ts`.
- Keep components accessible: labelled controls and keyboard support.
- Visual changes need a screenshot in the pull request.
