---
paths:
  - "**/*.test.ts"
  - "**/*.test.tsx"
---
# Testing rules

- A bug fix needs a failing test first, then the fix.
- Do not assert on log output; assert on returned values.
- Keep fixtures close to the test that uses them.
