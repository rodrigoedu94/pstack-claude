#!/usr/bin/env python3
"""Deterministic audit and self-test suite for Gemini Web pstack & skill portfolio."""
import argparse
import json
import os
import re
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

SKILL_DEAD_PATTERNS = [
    "muse-tools.md",
    "vibe-tools.md",
    "pi-tools.md",
    "setup-pstack/references/runtimes.md",
    "find-transcript.mjs",
    "claude-project-dir.mjs",
    "index-transcript.mjs",
    ".claude/skills/",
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

UNINSTALLED_POTETO_HELP_SKILLS = [
    "`/recall`",
    "`/ketchup-video`",
    "`/create-verification-skill`",
    "`/maintain-verification-skill`",
    "`/create-formal-verification-skill`",
    "`/maintain-formal-verification-skill`",
    "`/statechart`",
    "`/automate-me`",
    "`/correct`",
    "`/babysit`",
]

UNINSTALLED_WRITING_STYLE_SKILLS = [
    "generate-fresh-ideas",
    "prep-for-meetings",
    "get-more-perspectives",
]


def parse_frontmatter(text):
    """Extract top-level YAML frontmatter key-value pairs deterministically."""
    match = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.DOTALL)
    if not match:
        return {}
    meta = {}
    for line in match.group(1).splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            val = m.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            meta[m.group(1)] = val
    return meta


def audit_text(text, forbidden, required):
    """Pure audit of text against forbidden patterns and required substrings."""
    found_forbidden = [p for p in forbidden if p in text]
    missing_required = [r for r in required if r not in text]
    return {
        "ok": len(found_forbidden) == 0 and len(missing_required) == 0,
        "bytes": len(text.encode("utf-8")),
        "lines": len(text.splitlines()),
        "found_forbidden": found_forbidden,
        "missing_required": missing_required,
    }


def audit_file(path, forbidden, required):
    """Boundary wrapper reading a file from disk and delegating to audit_text."""
    if not os.path.exists(path):
        return {"ok": False, "error": f"missing file: {path}"}
    with open(path, encoding="utf-8") as f:
        return audit_text(f.read(), forbidden, required)


def audit_skill_contract(name, text):
    """Audit any portfolio skill SKILL.md (or worker.md) against runtime, policy, and routing invariants."""
    dead = [p for p in (FORBIDDEN_DEAD_PATTERNS + SKILL_DEAD_PATTERNS) if p in text]
    policy_violations = []
    routing_violations = []

    if name == "match-my-writing-style":
        if "Never send emails or messages directly" in text or "Never send an email directly" in text:
            policy_violations.append("draft_only_conflicts_with_gmail_direct_send")
        for missing in UNINSTALLED_WRITING_STYLE_SKILLS:
            if missing in text:
                policy_violations.append(f"uninstalled_skill_ref:{missing}")

    if name == "orquestracao-goldfish":
        if "Superpowers" in text:
            policy_violations.append("stale_superpowers_delegation")

    if name == "poteto-help":
        for missing in UNINSTALLED_POTETO_HELP_SKILLS:
            if missing in text:
                policy_violations.append(f"uninstalled_skill_ref:{missing}")

    if name == "slides":
        meta = parse_frontmatter(text)
        desc = meta.get("description", "")
        if "Medicina Legal" not in desc:
            routing_violations.append("generic_slides_description_risks_hijacking_general_decks")

    if name in ("swarm", "figure-it-out"):
        if "Gemini Web" not in text:
            routing_violations.append("missing_gemini_web_runtime_note")

    if name == "worker.md":
        if "Read <path>/worker.md" in text:
            policy_violations.append("cross_container_local_path_kickoff")

    ok = not dead and not policy_violations and not routing_violations
    return {
        "skill": name,
        "ok": ok,
        "bytes": len(text.encode("utf-8")),
        "dead_patterns": dead,
        "policy_violations": policy_violations,
        "routing_violations": routing_violations,
    }


def audit_tree_staging(poteto_dir):
    """Full staging-tree verification: expects all 22 playbooks, 24 principles, SKILL.md, worker.md, package.json."""
    if not os.path.isdir(poteto_dir):
        return {"ok": False, "mode": "staging", "error": f"missing dir: {poteto_dir}"}

    playbooks_dir = os.path.join(poteto_dir, "playbooks")
    principles_dir = os.path.join(poteto_dir, "principles")
    playbooks = sorted(f for f in os.listdir(playbooks_dir) if f.endswith(".md")) if os.path.isdir(playbooks_dir) else []
    principles = sorted(f for f in os.listdir(principles_dir) if f.endswith(".md")) if os.path.isdir(principles_dir) else []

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
    worker_path = os.path.join(poteto_dir, "worker.md")
    worker_exists = os.path.exists(worker_path)
    worker_check = (
        audit_skill_contract("worker.md", open(worker_path, encoding="utf-8").read())
        if worker_exists
        else {"ok": False, "error": "missing worker.md"}
    )
    pkg_exists = os.path.exists(os.path.join(poteto_dir, "package.json"))

    ok = (
        skill_check["ok"]
        and mapping_check["ok"]
        and worker_exists
        and worker_check["ok"]
        and pkg_exists
        and len(playbooks) == 22
        and len(principles) == 24
    )
    return {
        "ok": ok,
        "mode": "staging",
        "playbooks_count": len(playbooks),
        "principles_count": len(principles),
        "worker_exists": worker_exists,
        "worker_contract": worker_check,
        "package_json_exists": pkg_exists,
        "skill_md": skill_check,
        "gemini_web_tools_md": mapping_check,
    }


def audit_tree_live(poteto_dir, skill_md_text=None):
    """Live Gemini Web verification: audits in-memory SKILL.md (if given) and only materialized files on disk."""
    checked_count = 0
    results = {"mode": "live", "materialized_files": []}

    if skill_md_text is not None:
        results["skill_md"] = audit_text(skill_md_text, FORBIDDEN_DEAD_PATTERNS, REQUIRED_POTETO_SECTIONS)
        checked_count += 1
    else:
        skill_path = os.path.join(poteto_dir, "SKILL.md") if poteto_dir else ""
        if skill_path and os.path.exists(skill_path):
            results["skill_md"] = audit_file(skill_path, FORBIDDEN_DEAD_PATTERNS, REQUIRED_POTETO_SECTIONS)
            checked_count += 1
        else:
            results["skill_md"] = {"ok": True, "skipped": "in_memory_only_not_passed_via_skill_md"}

    if poteto_dir and os.path.isdir(poteto_dir):
        mapping_path = os.path.join(poteto_dir, "references", "gemini-web-tools.md")
        if os.path.exists(mapping_path):
            results["gemini_web_tools_md"] = audit_file(
                mapping_path, FORBIDDEN_DEAD_PATTERNS, REQUIRED_MAPPING_SECTIONS
            )
            results["materialized_files"].append("references/gemini-web-tools.md")
            checked_count += 1

        worker_path = os.path.join(poteto_dir, "worker.md")
        if os.path.exists(worker_path):
            with open(worker_path, encoding="utf-8") as f:
                results["worker_contract"] = audit_skill_contract("worker.md", f.read())
            results["materialized_files"].append("worker.md")
            checked_count += 1

        for subdir in ("principles", "playbooks", "scripts"):
            full = os.path.join(poteto_dir, subdir)
            if os.path.isdir(full):
                for fname in sorted(os.listdir(full)):
                    results["materialized_files"].append(f"{subdir}/{fname}")
        if os.path.exists(os.path.join(poteto_dir, "package.json")):
            results["materialized_files"].append("package.json")

    if checked_count == 0:
        results["ok"] = False
        results["error"] = "inconclusive: zero live artifacts audited (pass --skill-md or materialize gemini-web-tools.md)"
        return results

    checks = [
        results["skill_md"]["ok"],
        results.get("gemini_web_tools_md", {"ok": True})["ok"],
        results.get("worker_contract", {"ok": True})["ok"],
    ]
    results["checked_artifacts"] = checked_count
    results["ok"] = all(checks)
    return results


def run_negative_controls():
    """Seed 5 known-bad inputs and confirm every detector catches its target failure."""
    cases = {}

    with tempfile.TemporaryDirectory() as tmp:
        bad_skill = os.path.join(tmp, "bad_skill.md")
        with open(bad_skill, "w", encoding="utf-8") as f:
            f.write("## Non-negotiables\nSee agy-tools.md and opus @xhigh\n")
        res = audit_file(bad_skill, FORBIDDEN_DEAD_PATTERNS, REQUIRED_POTETO_SECTIONS)
        cases["dead_runtime_and_missing_sections"] = (
            (not res["ok"])
            and set(res["found_forbidden"]) == {"agy-tools.md", "opus @xhigh"}
            and "Batch reversible work" in res["missing_required"]
        )

    c_mail = audit_skill_contract(
        "match-my-writing-style",
        "Never send emails or messages directly. Route to prep-for-meetings.",
    )
    cases["writing_style_policy_conflict"] = (
        (not c_mail["ok"])
        and "draft_only_conflicts_with_gmail_direct_send" in c_mail["policy_violations"]
        and "uninstalled_skill_ref:prep-for-meetings" in c_mail["policy_violations"]
    )

    c_egm = audit_skill_contract(
        "orquestracao-goldfish",
        "Delegue codigo para a familia Superpowers.",
    )
    cases["egm_stale_superpowers"] = (
        (not c_egm["ok"]) and "stale_superpowers_delegation" in c_egm["policy_violations"]
    )

    c_slides = audit_skill_contract(
        "slides",
        "---\nname: slides\ndescription: Criador de SLIDES\n---\nPerito Medico-Legista",
    )
    cases["slides_routing_collision"] = (
        (not c_slides["ok"])
        and "generic_slides_description_risks_hijacking_general_decks" in c_slides["routing_violations"]
    )

    c_worker = audit_skill_contract(
        "worker.md",
        "Read <path>/worker.md before anything else.",
    )
    cases["worker_cross_container_path"] = (
        (not c_worker["ok"])
        and "cross_container_local_path_kickoff" in c_worker["policy_violations"]
    )

    return {"ok": all(cases.values()), "cases": cases}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Deterministic audit suite for Gemini Web pstack (staging & live) and skill portfolio."
    )
    parser.add_argument("poteto_dir", nargs="?", help="Path to poteto-mode directory")
    parser.add_argument(
        "--mode",
        choices=("auto", "staging", "live"),
        default="auto",
        help="Audit mode: staging (full 54-file tree), live (on-demand materialized files), or auto.",
    )
    parser.add_argument(
        "--skill-md",
        help="Path to poteto-mode SKILL.md (or '-' for stdin) in live mode.",
    )
    parser.add_argument(
        "--check-skill",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="Audit an additional portfolio skill file against runtime, policy, and routing contracts.",
    )
    args = parser.parse_args(argv)

    if not args.poteto_dir and not args.check_skill:
        parser.print_usage(sys.stderr)
        return 2

    report = {}
    ok_parts = []

    if args.poteto_dir:
        resolved_mode = args.mode
        if resolved_mode == "auto":
            resolved_mode = (
                "staging"
                if os.path.exists(os.path.join(args.poteto_dir, "SKILL.md"))
                else "live"
            )
        if resolved_mode == "staging":
            report["audit"] = audit_tree_staging(args.poteto_dir)
        else:
            skill_text = None
            if args.skill_md == "-":
                skill_text = sys.stdin.read()
            elif args.skill_md:
                with open(args.skill_md, encoding="utf-8") as f:
                    skill_text = f.read()
            report["audit"] = audit_tree_live(args.poteto_dir, skill_md_text=skill_text)
        ok_parts.append(report["audit"]["ok"])

    if args.check_skill:
        portfolio = []
        for spec in args.check_skill:
            if "=" not in spec:
                print(json.dumps({"ok": False, "error": f"invalid --check-skill spec: {spec}"}))
                return 2
            name, path = spec.split("=", 1)
            if not os.path.exists(path):
                portfolio.append({"skill": name, "ok": False, "error": f"missing file: {path}"})
                continue
            with open(path, encoding="utf-8") as f:
                portfolio.append(audit_skill_contract(name, f.read()))
        report["portfolio"] = portfolio
        ok_parts.append(all(item["ok"] for item in portfolio))

    report["negative_control"] = run_negative_controls()
    ok_parts.append(report["negative_control"]["ok"])
    report["ok"] = all(ok_parts)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
