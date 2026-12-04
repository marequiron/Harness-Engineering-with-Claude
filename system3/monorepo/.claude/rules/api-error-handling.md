---
paths:
  - "apps/api/**"
  - "packages/shared/**"
---
# API error handling rules

- Return typed error objects; never throw a bare string across a handler boundary.
- Map unknown failures to a 500 with a correlation id.
- Log the correlation id, not the raw payload.
