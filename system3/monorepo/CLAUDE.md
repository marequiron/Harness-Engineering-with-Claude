# Monorepo Team Guide

This repository is a multi-surface monorepo: a customer web app, an HTTP API and
a shared design-system package. Read the nearest package `CLAUDE.md` before
editing files in that package.

## Surfaces
- `apps/web` — customer-facing Next.js surface.
- `apps/api` — HTTP API, workers and persistence.
- `packages/ui` — shared design-system components.
- `packages/shared` — shared types and helpers.

## Commands
- `pnpm test` runs the unit suites.
- `pnpm lint` runs eslint across workspaces.
- `/review` runs the review slash command for a diff.
- `/incident-triage` starts a forked incident investigation.

## Rules
Path-scoped guidance lives in `.claude/rules/` and loads only when a matching
file is touched. Do not duplicate those rules in this file.

## Conventions
- Prefer the shared design system in `packages/ui` before adding a component.
- Keep cross-package types in `packages/shared`.
