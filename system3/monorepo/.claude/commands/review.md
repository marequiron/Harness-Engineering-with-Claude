---
description: Review a change for correctness, tests and scoped rules
argument-hint: <path-or-diff>
allowed-tools: Read, Grep, Glob
---
Review the requested change.

1. Read the diff and the nearest package `CLAUDE.md`.
2. Check that every touched path has its scoped rule applied.
3. Confirm new behavior has a test.
4. Report blocking issues first, then nits. Do not edit files.
