# Four-System Capstone — Reflection Brief

**Author:** Marion C. Requiron
**Date:** 2026-12-04
**Submission root:** `Harness practice/`

> **Scope note.** The official course `solution/` folders and the original
> `reflection-brief-template.md` were not available on this machine (the Teams
> link returned 404). Per your direction, the four systems are our own
> deterministic reference implementations, and this brief follows the brief
> prompts declared in the capstone kit's `capstone.config.json`. Every number
> and file path below comes from a real run captured in the submission; nothing
> is estimated or invented. All systems use recorded/scripted providers, so no
> `ANTHROPIC_API_KEY` was required and the results are reproducible offline.

---

## 1. Agentic loop — Claims Intake Agent

**What it does.** `run_case()` drives the conversation from the model's
`stop_reason` rather than from parsed prose. On `tool_use` it executes the
requested tools and loops; on `end_turn` it finalizes the case; any other stop
reason is treated as unexpected and escalated. A step budget
(`MAX_STEPS_DEFAULT = 8`) is a safety guard, not the primary exit condition.
The routing confidence floor is `CONFIDENCE_THRESHOLD = 0.8`.

**Test evidence.** `system1/evidence/01-pytest.log` ends with:

```text
30 passed
exit code: 0
```

**Run evidence.** `system1/evidence/02-run.log` and
`system1/runs/20261204T091907Z/summary.md`:

```text
cases: 6 routed: 3 escalated: 3
```

### Which `stop_reason` values appeared, and what did the loop do on each?

The six real traces (`system1/runs/20261204T091907Z/traces/*.jsonl`) contain
only two distinct stop reasons: **`tool_use`** and **`end_turn`**.

- On `tool_use`, the loop executes every requested tool, appends the tool
  results to the message history, and continues.
- On `end_turn`, the loop stops and finalizes. If a `route_claim` or
  `escalate_case` tool ran, that terminal action wins; otherwise the
  classification fallback routes a high-confidence, documented claim.
- Other values are handled defensively but did not occur in the happy-path
  fixture. `max_tokens` is covered by a test and produces
  `unexpected_stop_reason:max_tokens`; provider exhaustion produces
  `provider_exhausted`; exhausting the step budget produces
  `max_steps_exceeded`.

The code locations are `system1/claims_intake/agent.py:67` (the `tool_use`
branch), `agent.py:99` (the `end_turn` branch), and `agent.py:107` (the
unexpected-reason escalation).

### Which case escalated and why? How many iterations did it take?

Three of the six cases escalated, each after **3 iterations**:

| Case | Reason | Steps |
| --- | --- | ---: |
| CLM-1002 | `missing_documentation` | 3 |
| CLM-1003 | `urgent_review` | 3 |
| CLM-1005 | `unknown_claim_type` | 3 |

This is recorded in `system1/runs/20261204T091907Z/escalations.jsonl`. For
example, CLM-1003's trace shows `classify_claim` → `escalate_case` →
`end_turn`, which is why the urgent flag diverts to human review instead of
routing. CLM-1001, CLM-1004 and CLM-1006 routed; CLM-1006 finished in 2 steps
because the classification fallback was enough.

### What guard stops a runaway loop, and which anti-patterns does it avoid?

The guard is `MAX_STEPS_DEFAULT = 8` at `system1/claims_intake/agent.py:17`,
enforced by `for step in range(1, max_steps + 1)` at `agent.py:41`. When the
budget is exhausted the case escalates with `max_steps_exceeded` rather than
silently continuing.

It deliberately avoids three anti-patterns:

1. **Parsing text for the word "done".** The exit is the model's structured
   `stop_reason`, not a string match.
2. **Using a fixed iteration count as the primary exit.** The loop normally ends
   on `end_turn`; the cap only catches a genuine runaway.
3. **Ignoring unexpected reasons.** Any stop reason other than `tool_use` or
   `end_turn` escalates instead of being treated as success.

---

## 2. Context strategy — Retail Support Copilot

**What it does.** `retail_context` segments a long, multi-issue support
transcript into anchored issue threads, extracts identifiers (orders, claims,
billing cases, tracking numbers, amounts, dates, address), and renders a
position-aware compressed context. The same `count_tokens()` function is used
for the raw transcript, the compressed context, and the truncation control, so
the comparison is apples-to-apples.

**Test evidence.** `system2/evidence/01-pytest.log` ends with:

```text
30 passed
exit code: 0
```

**Run evidence.** `system2/evidence/02-run.log` and
`system2/runs/20261204T093109Z/budget.json`:

```text
tokens: raw=1329 compressed=444 reduction=66.59%
eval: full=6/6 control=1/6
```

### Original vs compressed token count — is it under 50%?

Yes. The raw transcript is **1,329 tokens**; the compressed context is **444
tokens**, a **66.59% reduction**. The budget gate is
`compressed_tokens < raw_tokens * 0.5` (`system2/retail_context/artifacts.py:26`),
and `budget.json` records `"passed": true` with `"target_pct": 50`.

The truncation control is **432 tokens**, deliberately close to the compressed
size so the comparison tests *placement and structure*, not just raw length.

### Which evaluation questions were answered correctly after compression?

All six were correct after compression, while the truncation control answered
only Q1. From `system2/runs/20261204T093109Z/eval.jsonl` and `report.md`:

| Question | Compressed | Control | Answer after compression |
| --- | --- | --- | --- |
| Q1 refund | PASS | PASS | `A-1042; refund $89.99` |
| Q2 tracking | PASS | FAIL | `TRK-88213; in transit` |
| Q3 missing part | PASS | FAIL | `power adapter by 2026-03-22` |
| Q4 warranty | PASS | FAIL | `W-7719; approved` |
| Q5 billing | PASS | FAIL | `$54.00; BILL-441` |
| Q6 address | PASS | FAIL | `742 Cedar Lane, Apt 3B, Springfield, IL 62704; effective 2026-03-25` |

The control only sees the first ~432 tokens of the raw transcript, so it gets
the early shoes/refund issue (Q1) and misses every later issue. The compressed
context keeps all six issues answerable.

### Where was critical info placed, and why?

The compressed output (`system2/runs/20261204T093109Z/compressed.md`) is
ordered:

1. `## Critical facts` first — orders, warranty claims, billing cases, amounts,
   and the new address.
2. `## Issue threads` in the middle — one line per thread with products, dates,
   tracking, signals, and status.
3. `## Open questions` last.

This is a deliberate lost-in-the-middle defence: the highest-value identifiers
(IDs, amounts, the address and effective date) are at the start, and the
follow-up questions are at the end, so the facts most likely to be dropped from
the middle are duplicated into the high-salience positions. The tests
`test_critical_facts_first_and_open_questions_last` and
`test_compression_contains_all_issue_anchors` enforce this.

---

## 3. Claude Code config — Multi-Surface Monorepo Team

**What it does.** `system3/monorepo` is a small but realistic multi-surface
repository configured for Claude Code. `team_config` validates the
configuration without any third-party dependency.

**Test evidence.** `system3/evidence/01-pytest.log` ends with:

```text
35 passed
exit code: 0
```

**Validator evidence.** `system3/evidence/02-validator.log` opens with the
summary and closes with exit code 0:

```text
OK 34/34 checks passed
... (34 per-check PASS lines) ...
exit code: 0
```

The full config tree is in `system3/evidence/03-config-tree.txt`.

### CLAUDE.md hierarchy and what each level owns

```text
monorepo/CLAUDE.md              repo-wide: surfaces, commands, rule location, conventions
monorepo/apps/web/CLAUDE.md     web surface: Next.js scope, component/data conventions
monorepo/apps/api/CLAUDE.md     API: handlers, typed errors, DB access, handler tests
monorepo/packages/ui/CLAUDE.md  design system: public API, accessibility, exports
monorepo/packages/shared/CLAUDE.md  shared types/helpers, no side effects
```

Each package file starts with a Claude Code `@-import` line,
`@../../CLAUDE.md`, which imports the root config; the validator resolves that
path and confirms it points at the root file. The root stays short and
scannable; package files own the details that only apply inside that workspace.

### Which rules are path-scoped, and why not in root CLAUDE.md?

| Rule file | `paths:` globs |
| --- | --- |
| `.claude/rules/api-error-handling.md` | `apps/api/**`, `packages/shared/**` |
| `.claude/rules/web-accessibility.md` | `apps/web/**`, `packages/ui/**` |
| `.claude/rules/testing.md` | `**/*.test.ts`, `**/*.test.tsx` |

These are kept out of the root file because they are irrelevant to most edits
and would dilute the always-loaded context. A path-scoped rule only appears
when a matching file is touched. The validator also fails a rule whose glob
matches no real file, so the scopes cannot silently rot.

### Why a forked skill, and what did the validator check?

`.claude/skills/incident-triage/SKILL.md` declares:

```yaml
name: incident-triage
context: fork
agent: general-purpose
```

The fork gives incident triage its own context window. A noisy investigation
(logs, greps, dead ends) does not pollute the main thread, and the skill is
instructed to return a summary only and never edit files or open pull requests.

The validator checks: root `CLAUDE.md` exists with title/surfaces/commands
sections; every package `CLAUDE.md` exists and its `@-import` resolves to the
root; every rule has non-empty `paths` globs that match at least one real file
and no duplicated globs; the commands directory has frontmatter with a
description, a body, and a kebab-case name; the skills directory has a directory
name matching the declared `name`, `context: fork`, a description, a kebab-case
name, an `agent`, and a non-empty body. Negative tests confirm a missing root
file, a duplicated glob, and a skill without `context: fork` all fail.

---

## 4. Layer 3 orchestrator — Multi-Shift Quality Monitoring

**What it does.** `shift_orchestrator` runs shifts A, B and C as fresh sessions.
Raw defects live in SQLite (cold tier); each shift receives only the compact
hot state plus the rows that survive a SQL pre-filter. It checkpoints after
every row, resumes after a crash, replays idempotently, forks read-only
investigations for critical defects, and appends one scratchpad line per shift.

**Test evidence.** `system4/evidence/01-pytest.log` ends with:

```text
33 passed
exit code: 0
```

**Run evidence.** `system4/evidence/02-run.log` and
`system4/runs/20261204T094945Z/`:

```text
shift A: 18 new defects
shift B: 18 new defects
shift C: 17 new defects
prefilter removed: 36 history rows
state: 152 bytes vs raw 8575 bytes
recovery: resumed 10 rows from 7, total 17
forks: 2
```

### How big is the carried-over state vs the raw data?

The carried hot state is **152 bytes** against a **8,575-byte** raw payload of
53 defects — about **1.77%** of the raw data. `hot_state.json` contains only
the shift, cursor, processed count, per-severity counts, and the open-critical
count:

```json
{"counts":{"critical":7,"high":12,"low":23,"medium":11},"critical_open":7,"cursor":"2026-03-02T06:00:00+00:00","processed":53,"shift":"C","version":1}
```

The 5,000-byte budget is enforced by `test_hot_state_under_5000_bytes` and the
CLI gate. Raw rows never enter the carried state; they stay in
`runs/20261204T094945Z/defects.db`.

### What did the SQL pre-filter remove before Claude saw anything?

The query is in `system4/shift_orchestrator/db.py`:

```sql
SELECT id, shift, surface, severity, status, created_at, summary
FROM defects
WHERE created_at > ? AND created_at <= ?
ORDER BY created_at, id
```

For shift C (`since` = end of shift B, `until` = end of shift C) the filter
returned **17** rows out of **53**, so **36 history rows were removed** before
the session saw any data. Shift B removed 18 and shift A removed 0, as recorded
in `runs/20261204T094945Z/manifest.json`.

### Show a crash + recovery: where did it resume from and how?

The demo deliberately crashes shift C after 7 rows:
`"simulated crash after 7 rows in shift C"`. Each processed row writes
`recovery/checkpoint.json`, which held **7 processed IDs** at the crash. The
resume path loaded that checkpoint, filtered those 7 IDs out of the same
17-row window, and processed the **remaining 10**. Final state:

```json
{
  "checkpoint_processed": 7,
  "resumed_rows": 10,
  "total_processed": 17,
  "duplicates": 0,
  "forks": 2
}
```

This is `runs/20261204T094945Z/recovery/recovery.json`. The resume test asserts
that the ID list is exactly 17 long with no duplicates, and a full replay of an
already-completed shift processes **0** new rows, proving idempotency.
`STALENESS_THRESHOLD_SECONDS = 300` (`shift_orchestrator/state.py`) marks a
session stale so it is replaced with a fresh one rather than resumed.

### What does a forked investigation get, and what does it NOT write back?

Each critical defect gets a read-only snapshot of itself and the related rows on
the same surface. Shift C produced two critical forks, `DEF-0042` and
`DEF-0049`, written to
`runs/20261204T094945Z/investigations/DEF-0042.md` and `DEF-0049.md`.

A fork **does not** write back: `Investigation.wrote_back` is `False`, the
orchestrator's counts are unchanged, and `hot_state.json` is byte-for-byte
unchanged after forking. The test
`test_fork_investigation_does_not_write_back` asserts all three. This keeps
investigation work isolated from the shared shift state.

### Scratchpad

`runs/20261204T094945Z/scratchpad.md` is exactly one line per shift:

```text
- shift A: 18 new defects, 2 critical
- shift B: 18 new defects, 3 critical
- shift C: 17 new defects, 2 critical
```

---

## 5. Cross-project synthesis

### Three architectural layers (named files)

| Layer | Where it lives (examples in this submission) | What it owns |
| --- | --- | --- |
| Agent/runtime loop (deterministic control flow) | `system1/claims_intake/agent.py` (`run_case`: the `tool_use` / `end_turn` / unexpected-`stop_reason` branches; step budget) and `system4/shift_orchestrator/orchestrator.py` (`run_shift`, `resume_shift`, crash injection, forked investigations) | Decides what happens next: continue, finalize, escalate, checkpoint, resume, or fork. The loop is code, not model text. |
| State/context layer | `system1/claims_intake/artifacts.py` (traces/queues/escalations written per run); `system2/retail_context/compress.py` + `retail_context/artifacts.py` (position-aware compressed context and the budget/eval artifacts); `system4/shift_orchestrator/db.py` + `state.py` (SQLite cold store, SQL window, hot `state.json`, checkpoint, one-line scratchpad) | Decides what information enters a session and what survives it: compressed context, durable rows, compact hot state, and per-row checkpoints. |
| Tooling/config/governance layer | `system1/claims_intake/tools.py` + `provider.py` (tool boundary / recorded provider); `system3/monorepo/CLAUDE.md` and package `CLAUDE.md` files (`@../../CLAUDE.md` imports), `.claude/rules/*.md`, `.claude/commands/review.md`, `.claude/skills/incident-triage/SKILL.md`; `system3/team_config/validator.py` (structural enforcement) | Exposes capabilities and guidance: callable tools, repo conventions, path-scoped rules, commands/skills, and automated checks that confirm the configuration is well-formed. |

The same pattern repeats: a deterministic loop consumes bounded state and calls
governed tools; configuration shapes behavior but the runtime enforces it.

### Deterministic enforcement vs. prompt-based guidance

**Deterministic (code enforces it, pass/fail or a hard branch):**
- `system1/claims_intake/agent.py`: the exit is the model's `stop_reason`
  (`tool_use` loops, `end_turn` finalizes, anything else escalates); guards
  `MAX_STEPS_DEFAULT = 8` and `CONFIDENCE_THRESHOLD = 0.8` force escalation on
  runaway/low-confidence cases (the 6-case run shows only `tool_use`/`end_turn`,
  11/6 steps).
- `system2/retail_context/artifacts.py`: the gate is arithmetic —
  `compressed_tokens < raw_tokens * 0.5` and the same `count_tokens()` measures
  raw/compressed/control (1,329 → 444, 66.59%, passed).
- `system4/shift_orchestrator/db.py` + `orchestrator.py` + `state.py`: the SQL
  pre-filter (`WHERE created_at > ? AND created_at <= ?`) admits only the window;
  a checkpoint is written after every row and resume skips processed IDs; a stale
  session is replaced (`STALENESS_THRESHOLD_SECONDS = 300`); forked
  investigations are read-only (`wrote_back = False`).
- `system3/team_config/validator.py`: structural rules are executable checks
  (root/package hierarchy, `@-import` resolves to root, rule globs match real
  files, command frontmatter/body, skill `context: fork`) — it exits nonzero on
  failure (`OK 34/34` here).

**Prompt/config guidance (steers the agent; content is not executed as logic):**
- `system3/monorepo/CLAUDE.md` and the package `CLAUDE.md` files (loaded via
  `@../../CLAUDE.md`) declare surfaces, conventions, and ownership.
- `.claude/rules/*.md` give path-scoped guidance (API error handling,
  accessibility, testing) that applies when matching files are touched.
- `.claude/commands/review.md` and `.claude/skills/incident-triage/SKILL.md`
  instruct *how* to review/triage (the skill is forked so it returns a summary
  only). The validator proves these artifacts exist and are well-formed; the text
  inside them guides behavior.

In short: code decides control flow, budgets, filtering, and pass/fail;
prompts/config decide intent and style within those bounds.

### Token-reduction strategies compared (System 2 vs. System 4, real numbers)

| Dimension | System 2 — context compression | System 4 — tiered state + pre-filter |
| --- | --- | --- |
| Goal | Fit a long transcript into context without losing answerability | Keep a multi-shift backlog operable across fresh sessions |
| Mechanism | Position-aware summarization (`compress.py`): critical facts first, issue threads middle, open questions last | Cold rows in SQLite (`db.py`), compact hot state + checkpoint (`state.py`), one scratchpad line/shift; only the time window is loaded |
| What is removed before use | Redundant transcript detail; middle content collapsed into anchored threads | Rows outside the window via SQL `WHERE created_at > ? AND created_at <= ?` (shift C: **17** returned of **53**, **36** history rows removed) |
| Size/result | Raw **1,329** → compressed **444** tokens (**66.59%** reduction, < 50% target); control **432** tokens | Hot state **152 bytes** vs raw payload **8,575 bytes** (~1.77% of raw), under the 5,000-byte budget |
| Quality/safety proof | Eval **6/6** correct on compressed vs **1/6** on the equal-sized truncation control | Crash/recovery: resumed **10** rows from checkpoint **7**, total **17**, **0** duplicates; replay is idempotent; forks are read-only (2 critical) |

System 2 reduces *how much text* represents the same information (semantic
compression, measured by tokens and Q&A correctness). System 4 reduces *what
enters context at all* (structural/state reduction, measured by bytes and row
counts) while preserving correctness through deterministic filtering and
checkpointed resume. Both keep the authoritative source outside the prompt (raw
transcript / SQLite) so compression never becomes the only copy.

---

## Evidence index

| System | Tests | Test log | Run log | Key run artifact |
| --- | ---: | --- | --- | --- |
| 1. Agentic loop | 30 | `system1/evidence/01-pytest.log` | `system1/evidence/02-run.log` | `system1/runs/20261204T091907Z/summary.md`, `traces/`, `escalations.jsonl` |
| 2. Context strategy | 30 | `system2/evidence/01-pytest.log` | `system2/evidence/02-run.log` | `system2/runs/20261204T093109Z/budget.json`, `eval.jsonl`, `compressed.md` |
| 3. Claude Code config | 35 | `system3/evidence/01-pytest.log` | `system3/evidence/02-validator.log` | `system3/evidence/03-config-tree.txt`, `system3/monorepo/**` |
| 4. Layer 3 orchestrator | 33 | `system4/evidence/01-pytest.log` | `system4/evidence/02-run.log` | `system4/runs/20261204T094945Z/{hot_state.json,manifest.json,recovery/,investigations/}` |

## Reproduction

Each system is self-contained with its own virtual environment. From the
submission root:

```powershell
# System 1
cd system1; .\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m claims_intake.run --all --runs-dir runs --run-id <id>

# System 2
cd system2; .\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m retail_context.run --all --runs-dir runs --run-id <id>

# System 3
cd system3; .\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m team_config.run --check monorepo --verbose

# System 4
cd system4; .\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m shift_orchestrator.run --demo --out runs\<id>
```

Test totals in this submission: **30 + 30 + 35 + 33 = 128 passing tests**.
