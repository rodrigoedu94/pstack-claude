# Gemini Web tool & connector mapping for pstack

Derived from `michael-denyer/pstack-claude`'s `references/agy-tools.md` and calibrated for **Gemini Web Tasks** (Remote Computer with Network Access enabled, Autonomous Web Browser, Parallel Subagents, Scheduled Actions, and Connected Apps).

## Gemini Web specific overrides (apply on top of the table below)

- **File read/write/shell:** Use `view_file`, `write_to_file`, and `execute_bash` (Linux Sandbox with outbound network access; never store secrets, API keys, or private credentials in the sandbox).
- **Skill references & scripts:** Read bundled files inside this skill (`playbooks/*.md`, `principles/*.md`, `worker.md`, `references/*.md`, `scripts/*`) via `get_skill_resources`.
- **Subagents (`poteto-agent`):** Gemini Web assigns the subagent model automatically (do not pass Cursor/Claude/Antigravity model slugs). Kick off every subagent with an explicit instruction to load `poteto-mode` and follow `worker.md` + `references/gemini-web-tools.md`.
- **Checklist (`TodoWrite` / `update_steps`):** Maintain multi-step checklists in `artifacts/planner/task.md` inside the sandbox workspace.
- **Persistence:** Sandbox disk is task-scoped. Persist durable config in Task Memory (`memory_save`) and permanent deliverables in Notion, Google Drive, or GitHub.

## Sandbox Tooling & Ephemerality (Gemini Web)

- **Ephemeral rootfs (`overlay`):** Each Gemini Web conversation starts from a clean base container image. Never assume `apt-get` installs persist across sessions.
- **Native fallbacks (zero install):** Use `grep -rn`, `find`, `awk`, and `jq` for file search and text filtering; use Python stdlib `sqlite3` for SQLite databases; use `node` for bundled JS scripts.
- **GitHub & `gh`:** Never store GitHub tokens in the sandbox or rely on `gh`. Use `@Mcp Typescript Server On Vercel` (Composio) for authenticated GitHub operations and `curl` / Python `urllib` for public read-only API calls.
- **On-demand bootstrap (idempotent):** If a session specifically needs `rg` (`ripgrep`) or the `sqlite3` CLI binary, run `python3 <setup-pstack>/scripts/ensure_tools.py rg` (or `sqlite3`) instead of ad-hoc installs.

## User's verified `@` Connected Apps & MCPs

| Connector (`@`) | Primary pstack usage |
| :--- | :--- |
| `@Context7` | Up-to-date official library/SDK docs (`investigation`, `feature`, `reframe`) |
| `@Firecrawl Fastmcp` | Clean full-page extraction of docs/repos (`investigation`, `reframe`, `regret-minimization`) |
| `@Tavily Mcp` | Deep agentic web search (`investigation`, `sharpen`, `regret-minimization`) |
| `@Gemini Docs` | Official Gemini API/SDK documentation |
| `@Gemini Notebook` | NotebookLM source synthesis & research |
| `@Linear` | Issues, projects, cycles, initiatives (`feature`, `bug-fix`, `multi-phase-plan`, `session-pickup`, `babysit`) |
| `@Notion MCP` | Engineering wiki, ADRs, proposals, pause/resume notes (`session-pickup`, `pause-safely`) |
| `@Mcp Typescript Server On Vercel` | Composio OAuth bridge for GitHub and external apps (`opening-a-pr`, `babysit`, `autonomous-run`) |
| `@Pd Connect` | Pipedream Connect automations and external triggers |
| `@Verify AI` | Independent factual verification layer (`prove-it-works`, `eval`, `clean-room`) |
| `@Workspace` | Gmail, Drive, Docs, Sheets, Slides, Calendar |
| `@oci-mcp-bridge` *(planned V2)* | Oracle Cloud ARM64 VM: ephemeral worktrees, allowlisted test/trace execution, T3 Code / GitHub Actions dispatch |

---

# Antigravity tool mapping for pstack

Refer to `references/agy-tools.md` in this repository for the full Antigravity (`agy`) base table. On Gemini Web, the overrides and sandbox tooling rules above take precedence over Antigravity defaults.
