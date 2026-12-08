#!/usr/bin/env python3
"""Deterministic upstream sync detector for backnotprop/pstack with positive and negative controls."""
import json
import sys
import urllib.request

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
UPSTREAM_URL = "https://api.github.com/repos/backnotprop/pstack/contents/skills"

INSTALLED_GEMINI_WEB = {
    "poteto-mode", "poteto-help", "setup-pstack", "architect", "arena",
    "benchmark-checklist", "blast-radius", "deslop", "figure-it-out", "how",
    "in-your-own-words", "interrogate", "ketchup", "no-comments", "no-prose",
    "reflect", "reframe", "sharpen", "show-me-your-work", "swarm", "tdd",
    "teach", "technical-writing", "typescript-best-practices", "unslop", "why",
}

INTENTIONALLY_EXCLUDED = {
    "bro",  # covered by bro-qol
    "recall",
    "correct",
    "automate-me",
    "ketchup-video",
    "make-bot-ui",
    "statechart",
    "create-verification-skill",
    "maintain-verification-skill",
    "create-formal-verification-skill",
    "maintain-formal-verification-skill",
}


def fetch_upstream_skills():
    req = urllib.request.Request(UPSTREAM_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=12) as resp:
        items = json.loads(resp.read().decode("utf-8"))
    if not isinstance(items, list) or not items:
        raise ValueError("Invalid or empty upstream skills payload")
    return sorted(
        item["name"]
        for item in items
        if isinstance(item, dict)
        and item.get("type") == "dir"
        and not item.get("name", "").startswith("principle-")
    )


def compare_catalog(upstream_skills, installed=INSTALLED_GEMINI_WEB, excluded=INTENTIONALLY_EXCLUDED):
    if not upstream_skills:
        return {"ok": False, "error": "empty upstream skill list"}
    upstream_set = set(upstream_skills)
    tracked_upstream = installed - {"deslop"}  # deslop comes from pstack-claude fork
    new_in_upstream = sorted(upstream_set - installed - excluded)
    removed_from_upstream = sorted(tracked_upstream - upstream_set)
    return {
        "ok": True,
        "in_sync": len(new_in_upstream) == 0 and len(removed_from_upstream) == 0,
        "upstream_count": len(upstream_set),
        "installed_count": len(installed),
        "excluded_count": len(excluded),
        "new_in_upstream": new_in_upstream,
        "removed_from_upstream": removed_from_upstream,
    }


def run_self_tests():
    base_upstream = sorted((INSTALLED_GEMINI_WEB - {"deslop"}) | INTENTIONALLY_EXCLUDED)
    pos = compare_catalog(base_upstream)
    pos_ok = pos["ok"] and pos["in_sync"] and pos["new_in_upstream"] == [] and pos["removed_from_upstream"] == []

    # Negative control 1: seeded new skill in upstream must trigger drift
    neg1 = compare_catalog(base_upstream + ["seeded-new-skill"])
    neg1_ok = neg1["ok"] and (not neg1["in_sync"]) and neg1["new_in_upstream"] == ["seeded-new-skill"]

    # Negative control 2: seeded removal + empty payload must be caught
    neg2_removed = compare_catalog([s for s in base_upstream if s != "no-prose"])
    neg2_empty = compare_catalog([])
    neg2_ok = (
        neg2_removed["ok"]
        and (not neg2_removed["in_sync"])
        and neg2_removed["removed_from_upstream"] == ["no-prose"]
        and (not neg2_empty["ok"])
    )

    return {
        "ok": pos_ok and neg1_ok and neg2_ok,
        "positive_control": {"ok": pos_ok, "in_sync": pos["in_sync"]},
        "negative_control_new_skill": {"ok": neg1_ok, "detected": neg1["new_in_upstream"]},
        "negative_control_removed_and_empty": {
            "ok": neg2_ok,
            "detected_removed": neg2_removed["removed_from_upstream"],
            "rejected_empty": not neg2_empty["ok"],
        },
    }


def main():
    args = sys.argv[1:]
    if "--self-test" in args:
        res = run_self_tests()
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["ok"] else 1)

    try:
        upstream = fetch_upstream_skills()
        live = compare_catalog(upstream)
        tests = run_self_tests()
        out = {"ok": live["ok"] and tests["ok"], "live_sync": live, "self_tests": tests}
        print(json.dumps(out, indent=2))
        sys.exit(0 if out["ok"] else 1)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
