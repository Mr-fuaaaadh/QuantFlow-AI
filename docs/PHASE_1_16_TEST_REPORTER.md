# Phase 1.16 — Professional Local Test Reporter

**Status:** feature branch / Draft PR. Display-only developer utility, not deployed.

## Purpose and scope

Make the Windows PowerShell test run easier to read without changing existing GitHub CI, pytest configuration, broker integrations or database operations.

## Inputs

- Local backend pytest suite and existing Python 3.11+ virtual environment
- Optional `--basetemp`, `--color`, `--max-failure-lines` and pytest selectors after `--`

## Run on Windows

From `C:\Users\USER\QuantFlow-AI\backend`:

```powershell
python tools/run_tests.py
```

Select only some tests:

```powershell
python tools/run_tests.py -- -k approval
```

Show ANSI colors even when redirected:

```powershell
python tools/run_tests.py --color always
```

Default `--basetemp=.pytest_temp` avoids the previously observed Windows default Temp ACL issue. **Pytest owns and may delete the contents of this directory.** Do not place any valuable data inside it. Run from the backend directory or any directory: the runner switches to the backend directory.

## Outputs and failure behavior

The runner prints a branded PASS/FAIL summary, passed/failed/error/skipped counts, warnings grouped by category, duration, skipped reasons and abbreviated failure tracebacks. It preserves the original pytest process exit status (including collection errors, no tests collected, interrupts and usage errors). A nonzero pytest status must never display PASS. Color is auto-enabled only for interactive consoles, can be forced or disabled, and respects `NO_COLOR`.

The existing CI command `python -m pytest -q` is **unchanged**. The reporter suppresses pytest's terminal output **only for this local command** and uses pytest hooks to gather results. Report tests use fake pytest reports and never start MT5 or connect to a database.

## Data provenance, security and non-goals

All displayed numbers come from the local pytest run, not market data. The tool never creates approval receipts, touches MT5, starts a server, imports real history, places orders, trains AI, deploys anything or authorizes research. No market data or secrets should be printed by tests. Successful tests are not independent timestamp/DST or broker-session evidence.

## Acceptance and dependencies

- Python 3.11+, installed pytest, existing backend test dependencies.
- Run `python -m pytest -q --basetemp=.pytest_temp` to confirm regression suite remains intact.
- Run `python tools/run_tests.py` locally and confirm output and exit status.
- Review the Draft PR and CI before any merge. Explicit user approval is required to merge.
