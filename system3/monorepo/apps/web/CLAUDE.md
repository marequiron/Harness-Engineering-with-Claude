<!-- extends: ../../CLAUDE.md -->
# apps/web

## Scope
Owns the customer web surface built with Next.js. Route handlers and React
components live here; shared primitives come from `packages/ui`.

## Conventions
- Components live in `src/components`.
- Use the shared design system before adding a new component.
- Server data fetching stays in `src/app`; components stay presentational.
