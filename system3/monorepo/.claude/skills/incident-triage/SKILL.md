---
name: incident-triage
description: Triage a production incident in a forked context without polluting the main thread
context: fork
agent: general-purpose
allowed-tools: Read, Grep, Glob, Bash
---
Triage the reported incident.

1. Identify the affected surface and the last known good deploy.
2. Collect evidence: logs, error codes and recent changes.
3. Produce a short timeline and a suspected cause.
4. Return the summary only; do not edit files or open pull requests.
