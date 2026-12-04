# Harness Engineering with Claude — Four-System Capstone

Deterministic reference implementations of the four capstone systems, with tests,
captured run artifacts and a reflection brief. Every model provider is
recorded/scripted, so all runs are reproducible offline and no `ANTHROPIC_API_KEY`
is required.

## What's here

| Folder | System | Tests | Captured evidence |
| --- | --- | ---: | --- |
| `system1/` | Agentic loop — claims intake driven by the model's `stop_reason` | 30/30 | 6 cases → 3 routed / 3 escalated; traces in `system1/runs/20261204T091907Z/` |
| `system2/` | Context strategy — position-aware compression | 30/30 | 1,329 → 444 tokens (66.59% reduction); eval 6/6 full vs 1/6 control |
| `system3/` | Claude Code config — `CLAUDE.md` hierarchy, path-scoped rules, slash command, forked skill, validator | 35/35 | validator `OK 34/34`; config tree in `system3/evidence/03-config-tree.txt` |
| `system4/` | Layer 3 orchestrator — fresh shift sessions, tiered state, SQL pre-filter, crash recovery, forked investigations | 33/33 | shift C = 17 new defects; hot state 152 B vs 8,575 B raw; crash resumed 10 from 7 with 0 duplicates |

`reflection-brief.md` answers the capstone brief prompts using only these
captured runs. `submission.zip` is the packaged submission (same contents as
this repo, without git metadata).

## Running a system

Each system is self-contained. Example for System 1 (PowerShell):

```powershell
cd system1
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m claims_intake.run --all --runs-dir runs --run-id demo
```

Run commands for the others:

```powershell
# System 2
python -m retail_context.run --all --runs-dir runs --run-id demo

# System 3
python -m team_config.run --check monorepo --verbose

# System 4
python -m shift_orchestrator.run --demo --out runs\demo
```

## Notes

- The official course `solution/` folders and the original reflection-brief
  template were unavailable on this machine; these are our own implementations
  built from the capstone specification. See the scope note at the top of
  `reflection-brief.md`.
- Evidence logs were normalized to UTF-8 and local absolute paths were replaced
  with repo-relative paths. Pass counts, token counts and byte sizes are
  unchanged.
