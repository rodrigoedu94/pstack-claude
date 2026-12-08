#!/usr/bin/env python3
"""Deterministic Gemini Web skill compiler for pstack-claude (zero external dependencies)."""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile

GEMINI_WEB_BANNER = (
    "> **Gemini Web Note:** Resolve platform primitives via `poteto-mode`'s "
    "`references/gemini-web-tools.md`. `invoke_subagent` runs all subagents in "
    "`inherit`/`auto` mode inside isolated containers (no `model`, `subagent_type`, "
    "or reasoning-effort parameter)."
)

FOREIGN_RUNTIME_LINE_RE = re.compile(
    r"^On (?:Codex|GitHub Copilot|Muse|Antigravity|Vibe|Pi), read the \[platform mapping\]\([^\)]+\).*$\n?",
    re.MULTILINE,
)

DEAD_SECTION_RE = re.compile(
    r"^## (?:Models|Reasoning effort)\b.*?(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)

FRONTMATTER_RE = re.compile(r"^(---\s*\n.*?\n---\s*\n)", re.DOTALL)

FORBIDDEN_AFTER_BUILD = [
    "codex-tools.md",
    "copilot-tools.md",
    "muse-tools.md",
    "agy-tools.md",
    "vibe-tools.md",
    "pi-tools.md",
    "opus @xhigh",
    "## Models",
    "## Reasoning effort",
]

PRESERVE_VERBATIM_SKILLS = {"poteto-mode", "setup-pstack", "poteto-help", "reflect"}


def strip_foreign_runtime_blocks(text):
    """Remove non-Gemini runtime mapping lines and Models/Reasoning effort sections."""
    runtime_matches = FOREIGN_RUNTIME_LINE_RE.findall(text)
    cleaned = FOREIGN_RUNTIME_LINE_RE.sub("", text)

    section_matches = DEAD_SECTION_RE.findall(cleaned)
    cleaned = DEAD_SECTION_RE.sub("", cleaned)

    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip() + "\n"
    return cleaned, {
        "removed_runtime_lines": len(runtime_matches),
        "removed_sections": len(section_matches),
    }


def ensure_gemini_web_banner(text):
    """Insert Gemini Web Note immediately after YAML frontmatter if absent (idempotent)."""
    if "Gemini Web" in text[:800]:
        return text, False
    match = FRONTMATTER_RE.match(text)
    if match:
        head = match.group(1)
        body = text[match.end():].lstrip("\n")
        return f"{head}{GEMINI_WEB_BANNER}\n\n{body}", True
    return f"{GEMINI_WEB_BANNER}\n\n{text.lstrip()}", True


def transform_skill_md(text):
    """Deterministically transform an upstream SKILL.md into Gemini Web form."""
    before_bytes = len(text.encode("utf-8"))
    stripped, stats = strip_foreign_runtime_blocks(text)
    final, banner_added = ensure_gemini_web_banner(stripped)
    after_bytes = len(final.encode("utf-8"))
    leftover = [p for p in FORBIDDEN_AFTER_BUILD if p in final]
    return final, {
        "bytes_before": before_bytes,
        "bytes_after": after_bytes,
        "bytes_saved": before_bytes - after_bytes,
        "banner_added": banner_added,
        "leftover_forbidden": leftover,
        **stats,
    }


def build_directory(src_skills_dir, out_dir, include_skills=None):
    """Compile a directory of upstream skills into a clean Gemini Web staging tree."""
    if not os.path.isdir(src_skills_dir):
        return {"ok": False, "error": f"missing source dir: {src_skills_dir}"}
    os.makedirs(out_dir, exist_ok=True)
    entries = sorted(
        d for d in os.listdir(src_skills_dir)
        if os.path.isdir(os.path.join(src_skills_dir, d))
        and (include_skills is None or d in include_skills)
    )
    results = []
    total_before = 0
    total_after = 0
    for skill in entries:
        src = os.path.join(src_skills_dir, skill)
        dst = os.path.join(out_dir, skill)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        skill_md = os.path.join(dst, "SKILL.md")
        if not os.path.exists(skill_md):
            results.append({"skill": skill, "ok": False, "error": "missing SKILL.md"})
            continue
        if skill in PRESERVE_VERBATIM_SKILLS:
            size = os.path.getsize(skill_md)
            total_before += size
            total_after += size
            results.append({"skill": skill, "ok": True, "mode": "preserved_verbatim", "bytes": size})
            continue
        with open(skill_md, encoding="utf-8") as f:
            raw = f.read()
        transformed, stats = transform_skill_md(raw)
        with open(skill_md, "w", encoding="utf-8") as f:
            f.write(transformed)
        total_before += stats["bytes_before"]
        total_after += stats["bytes_after"]
        results.append({
            "skill": skill,
            "ok": len(stats["leftover_forbidden"]) == 0,
            "mode": "compiled",
            **stats,
        })

    return {
        "ok": all(r["ok"] for r in results) and len(results) > 0,
        "skills_count": len(results),
        "bytes_before": total_before,
        "bytes_after": total_after,
        "bytes_saved": total_before - total_after,
        "skills": results,
    }


def run_self_test():
    """Verify stripping, banner injection, idempotency, preservation, and negative control."""
    sample_upstream = """---
name: sample-swarm
description: Fan out N parallel workers.
---
# Sample Swarm

On Codex, read the [platform mapping](../poteto-mode/references/codex-tools.md), including its per-skill notes.

On GitHub Copilot, read the [platform mapping](../poteto-mode/references/copilot-tools.md), including its per-skill notes.

On Antigravity, read the [platform mapping](../poteto-mode/references/agy-tools.md), including its per-skill notes.

## Phase A: Frame

Keep this core workflow intact.

## Models

- swarm workers: `opus`

## Reasoning effort

Example: `opus @xhigh`.
"""
    raw_has_forbidden = all(p in sample_upstream for p in ("codex-tools.md", "agy-tools.md", "opus @xhigh"))
    first_out, stats1 = transform_skill_md(sample_upstream)
    second_out, stats2 = transform_skill_md(first_out)

    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "src")
        out = os.path.join(tmp, "out")
        os.makedirs(os.path.join(src, "sample-swarm"))
        with open(os.path.join(src, "sample-swarm", "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(sample_upstream)
        dir_res = build_directory(src, out)

    checks = {
        "negative_control_raw_had_dead_patterns": raw_has_forbidden,
        "stripped_all_forbidden_patterns": len(stats1["leftover_forbidden"]) == 0,
        "removed_3_runtime_lines_and_2_sections": stats1["removed_runtime_lines"] == 3 and stats1["removed_sections"] == 2,
        "preserved_frontmatter_and_core_body": "name: sample-swarm" in first_out and "Keep this core workflow intact." in first_out,
        "injected_gemini_web_banner": stats1["banner_added"] and "Gemini Web Note" in first_out,
        "idempotent_second_pass_byte_identical": first_out == second_out and (not stats2["banner_added"]),
        "directory_build_passed": dir_res["ok"] and dir_res["bytes_saved"] > 0,
    }
    return {"ok": all(checks.values()), "checks": checks, "stats": stats1}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compile upstream pstack skills for Gemini Web.")
    parser.add_argument("--self-test", action="store_true", help="Run deterministic self-test suite.")
    parser.add_argument("--src", help="Source skills directory (e.g., plugins/pstack/skills).")
    parser.add_argument("--out", help="Output staging directory.")
    parser.add_argument("--include", nargs="*", help="Optional subset of skill names to build.")
    args = parser.parse_args(argv)

    if args.self_test:
        res = run_self_test()
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1

    if not args.src or not args.out:
        parser.print_usage(sys.stderr)
        return 2

    res = build_directory(args.src, args.out, include_skills=args.include)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
