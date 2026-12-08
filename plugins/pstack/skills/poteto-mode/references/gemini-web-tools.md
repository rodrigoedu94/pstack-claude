# Gemini Web Tool & Connector Mapping for pstack

Native runtime mapping for **Gemini Web** (Linux Sandbox with outbound HTTPS, Autonomous Web Browser, Parallel Subagents, Scheduled Actions, Persistent Memory, and `@` Connected Apps).

## Core Primitive Mapping

| pstack concept | Gemini Web native primitive |
| :--- | :--- |
| Read / write files | `view_file` / `write_to_file` |
| Run shell / scripts | `execute_bash` (background management via `manage_task`) |
| Search files / text | `grep -rn`, `find`, `awk`, `jq` (or bootstrap `rg` on demand via `ensure_tools.py`) |
| SQLite queries | Python 3 stdlib `sqlite3` (or bootstrap CLI `sqlite3` via `ensure_tools.py`) |
| Read skill files | `lookup_skills` (SKILL.md) and `get_skill_resources` (`playbooks/`, `principles/`, `references/`, `scripts/`) |
| Spawn subagent(s) | `invoke_subagent` (parallel calls in one turn; async wakeup; inspect via `conversations:list` + `conversations:read`) |
| Steer subagent | `send_message` |
| Ask fixed-choice question | `ask_question` |
| Multi-step checklist | `artifacts/planner/task.md` inside the sandbox workspace |
| Durable config & rules | Persistent Memory (`memory_save` / `memory_view`) |
| Web search / browsing | `google:search`, `google:browse`, `web_browser_agent:actuate` |
| Recurring / scheduled runs | Native scheduled actions skill |
| External apps (GitHub, Linear, Notion, Vercel, Slack, Drive, Figma, Firecrawl, Tavily) | `@Mcp Typescript Server On Vercel` (Composio) or direct `@` connectors |

## Subagent & Model Policy (Gemini Web)

- `invoke_subagent` accepts only `description`, `role`, and `explanation`. There is **no `model` or reasoning-effort parameter** and **no local `pstack-models.md`**.
- Every subagent implicitly runs in `inherit`/`auto` mode on the platform-assigned model.
- For `arena` and `interrogate`, skip cross-family judging and explicitly state that cross-family model diversity was not established.
- Every subagent kickoff must be self-contained (pass goal, constraints, IDs, current date, and instruction to follow `poteto-mode` + `worker.md`).

## Sandbox Tooling & Ephemerality

- **Ephemeral rootfs (`overlay`):** Each chat starts from a clean Linux container. Do not assume `apt-get` installs persist across conversations.
- **Preinstalled runtimes:** `python3`, `node`, `npm`, `git`, `curl`, `grep`, `find`, `awk`, `jq`, Python stdlib `sqlite3`, plus passwordless `sudo -n apt-get` and outbound HTTPS.
- **On-demand bootstrap:** Run `python3 <setup-pstack>/scripts/ensure_tools.py rg sqlite3` only when a session specifically needs `rg` or the `sqlite3` CLI.
- **Security rule:** Never store GitHub tokens, API keys, or private credentials in the sandbox or rely on `gh`. Use `@Mcp Typescript Server On Vercel` for authenticated GitHub/app operations and `curl` / `urllib` (with required `User-Agent`) for public read-only requests.
- **Bundled JS scripts:** `package.json` sets `"type": "module"`, so `scripts/check-playbooks.js` and `scripts/resume.js` run with `node`. `scripts/worktree-audit.js` is not applicable in Gemini Web.

## Verified `@` Connectors (Explicit Mention Required)

| Connector (`@`) | Primary pstack usage |
| :--- | :--- |
| `@Mcp Typescript Server On Vercel` | Authenticated OAuth bridge (10 active apps: GitHub, Linear, Notion, Vercel, Google Drive, Figma, Slack, Firecrawl, Tavily, `custom_mcp_agente`) |
| `@Context7` | Official library and SDK documentation |
| `@Firecrawl Fastmcp` | Clean full-page extraction of docs and repos |
| `@Tavily Mcp` | Deep agentic web search |
| `@Gemini Docs` / `@Gemini Notebook` | Official Gemini API docs and NotebookLM synthesis |
| `@Linear` / `@Notion MCP` | Direct issue tracking, engineering wiki, ADRs, and handoff notes |
| `@Pd Connect` / `@Verify AI` / `@Workspace` | Automations, factual verification, and Google Workspace |
