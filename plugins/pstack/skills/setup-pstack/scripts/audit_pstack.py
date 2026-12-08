#!/usr/bin/env python3
"""Deterministic audit and self-test suite for Gemini Web pstack optimization."""
import json
import os
import sys
import tempfile

FORBIDDEN_DEAD_PATTERNS = [
    "codex-tools.md",
    "copilot-tools.md",
    "agy-tools.md",
    "CLAUDE_CODE_ENABLE_TODO_TOOLS",
    "mcp__ccd_turn__update_plan",
    'TypeName: "self"',
    'TypeName: "research"',
    "~/.gemini/config/pstack-models.md",
    "opus @xhigh",
]

REQUIRED_POTETO_SECTIONS = [
    "## Non-negotiables",
    "## Principles",
    "## Autonomy",
    "## Subagents (Gemini Web)",
    "## Writing the reply",
    "## Playbooks",
    "Batch reversible work",
]

REQUIRED_MAPPING_SECTIONS = [
    "## Core Primitive Mapping",
    "## Subagent & Model Policy (Gemini Web)",
    "## Sandbox Tooling & Ephemerality",
    "## Verified `@` Connectors",
]


def audit_file(path, forbidden, required):
    if not os.path.exists(path):
        return {"ok": False, "error": f"missing file: {path}"}
    text = open(path, encoding="utf-8").read()
    found_forbidden = [p for p in forbidden if p in text]
    missing_required = [r for r in required if r not in text]
    return {
        "ok": len(found_forbidden) == 0 and len(missing_required) == 0,
        "bytes": len(text.encode("utf-8")),
        "lines": len(text.splitlines()),
        "found_forbidden": found_forbidden,
        "missing_required": missing_required,
    }


def audit_tree(poteto_dir):
    if not os.path.isdir(poteto_dir):
        return {"ok": False, "error": f"missing dir: {poteto_dir}"}
    playbooks = sorted(
        f for f in os.listdir(os.path.join(poteto_dir, "playbooks")) if f.endswith(".md")
    ) if os.path.isdir(os.path.join(poteto_dir, "playbooks")) else []
    principles = sorted(
        f for f in os.listdir(os.path.join(poteto_dir, "principles")) if f.endswith(".md")
    ) if os.path.isdir(os.path.join(poteto_dir, "principles")) else []

    skill_check = audit_file(
        os.path.join(poteto_dir, "SKILL.md"),
        FORBIDDEN_DEAD_PATTERNS,
        REQUIRED_POTETO_SECTIONS,
    )
    mapping_check = audit_file(
        os.path.join(poteto_dir, "references", "gemini-web-tools.md"),
        FORBIDDEN_DEAD_PATTERNS,
        REQUIRED_MAPPING_SECTIONS,
    )
    worker_exists = os.path.exists(os.path.join(poteto_dir, "worker.md"))
    pkg_exists = os.path.exists(os.path.join(poteto_dir, "package.json"))

    ok = (
        skill_check["ok"]
        and mapping_check["ok"]
        and len(playbooks) == 22
        and len(principles) == 24
        and worker_exists
        and pkg_exists
    )
    return {
        "ok": ok,
        "playbooks_count": len(playbooks),
        "principles_count": len(principles),
        "worker_exists": worker_exists,
        "package_json_exists": pkg_exists,
        "skill_md": skill_check,
        "gemini_web_tools_md": mapping_check,
    }


def run_negative_controls():
    """Seed known-bad inputs and confirm the auditor catches every mismatch."""
    with tempfile.TemporaryDirectory() as tmp:
        bad_skill = os.path.join(tmp, "bad_skill.md")
        with open(bad_skill, "w", encoding="utf-8") as f:
            f.write("## Non-negotiables\nSee agy-tools.md and opus @xhigh\n")
        res = audit_file(bad_skill, FORBIDDEN_DEAD_PATTERNS, REQUIRED_POTETO_SECTIONS)
        caught_forbidden = set(res["found_forbidden"]) == {"agy-tools.md", "opus @xhigh"}
        caught_missing = "Batch reversible work" in res["missing_required"]
        return {
            "ok": (not res["ok"]) and caught_forbidden and caught_missing,
            "caught_forbidden": res["found_forbidden"],
            "caught_missing_count": len(res["missing_required"]),
        }


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "usage": "audit_pstack.py <poteto-mode-dir>"}))
        sys.exit(2)

    poteto_dir = sys.argv[1]
    report = {
        "audit": audit_tree(poteto_dir),
        "negative_control": run_negative_controls(),
    }
    report["ok"] = report["audit"]["ok"] and report["negative_control"]["ok"]
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
