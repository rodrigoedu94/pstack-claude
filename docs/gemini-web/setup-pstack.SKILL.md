---
name: setup-pstack
description: "Audit and calibrate pstack in Gemini Web. Runs deterministic environment probes (scripts/probe_env.py), on-demand sandbox tool bootstrap (scripts/ensure_tools.py), skill-tree integrity checks (scripts/audit_pstack.py), upstream drift checks (scripts/sync_upstream.py), and 80% ASD-STE100 linting (scripts/ste_lint.py)."
---
> **MANDATORY GEMINI WEB REAL-PROBE RULE (ANTI-HALLUCINATION):**
> Never answer `/setup-pstack` by reciting prior memory or documentation.
> 1. Execute `scripts/probe_env.py` via `execute_bash` to collect live runtime evidence.
> 2. Probe actual available tools and `@` connectors in the live session (`PROVEN_LIVE` vs `NOT_LOADED_IN_SESSION` vs `UNAVAILABLE`).
> 3. Run `scripts/audit_pstack.py`, `scripts/sync_upstream.py`, or `scripts/ste_lint.py` when auditing integrity, upstream drift, or STE compliance.
> 4. Report observed output before updating `workflows/pstack_operational_profile` in Task Memory.

# Setup pstack (Gemini Web)

## Runtime Model Policy

Gemini Web's `invoke_subagent` has no `model` or reasoning-effort parameter, and there is no local `pstack-models.md` file or automatic `SessionStart` hook. Every role runs implicitly in `inherit`/`auto` mode on the platform-assigned model.

## Bundled Scripts

- `scripts/probe_env.py`: deterministic JSON probe of platform, required binaries (`python3`, `node`, `npm`, `git`, `curl`), native fallbacks (`python_sqlite3`, `grep`, `find`, `awk`, `jq`), optional apt tools (`rg`, `sqlite3`), and outbound HTTPS reachability.
- `scripts/ensure_tools.py [--dry-run] <rg|sqlite3>`: idempotent allowlisted `apt-get` bootstrap for ephemeral sessions that explicitly require `rg` or the `sqlite3` CLI.
- `scripts/audit_pstack.py <poteto-mode-dir>`: verifies `poteto-mode` file integrity (22 playbooks, 24 principles, `worker.md`, `package.json`), zero dead multi-runtime text, required Gemini Web sections, and runs a seeded negative control.
- `scripts/sync_upstream.py [--self-test]`: compares the active Gemini Web skill catalog live against `backnotprop/pstack` on GitHub and runs positive + seeded negative drift controls.
- `scripts/ste_lint.py [--self-test | <file>]`: deterministic `80% ASD-STE100` linter (sentence length, paragraph limits, unapproved AI-slop substitutions, and anti-fact-loss coverage check) with positive + seeded negative controls.

## Execution Steps

1. Run `python3 <setup-pstack>/scripts/probe_env.py` and inspect the workspace directory.
2. Inventory live declared tools vs. on-demand native skills vs. `@` MCP connectors not loaded in this session.
3. If `rg` or `sqlite3` CLI is needed for the current task, run `python3 <setup-pstack>/scripts/ensure_tools.py <tools>`.
4. Present the observed table (`PROVEN_LIVE` / `NOT_LOADED_IN_SESSION` / `UNAVAILABLE`) and update `workflows/pstack_operational_profile` in Task Memory only if state changed.
