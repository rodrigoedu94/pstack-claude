#!/usr/bin/env python3
"""Deterministic 80% ASD-STE100 linter (Karpathy Ladder Rung 1) with positive and negative controls."""
import json
import re
import sys

UNAPPROVED_REPLACEMENTS = {
    "utilize": "use",
    "utilizes": "uses",
    "utilizing": "using",
    "ensure": "make sure",
    "ensures": "makes sure",
    "commence": "start",
    "commencing": "starting",
    "prior to": "before",
    "replenish": "fill",
    "replenished": "filled",
    "approximately": "about",
    "in order to": "to",
    "facilitate": "help",
    "leverage": "use",
    "terminate": "stop",
    "delve": "examine",
    "holistic": "complete",
    "synergistic": "combined",
}

TOKEN_RE = re.compile(r"\b(?:[A-Z]{2,}(?:-[A-Z0-9]+)+|[0-9]+(?:\.[0-9]+)?%?)\b")


def split_sentences(text):
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    raw = re.split(r"(?<=[.!?])\s+", cleaned.strip())
    return [s.strip() for s in raw if s.strip()]


def lint_text(text, mode="procedural", source_text=None):
    max_words = 20 if mode == "procedural" else 25
    issues = []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    for pi, para in enumerate(paragraphs, 1):
        sents = split_sentences(para)
        if len(sents) > 6:
            issues.append({"rule": "PARAGRAPH_LIMIT", "paragraph": pi, "sentences": len(sents), "limit": 6})

    sentences = split_sentences(text)
    for idx, sent in enumerate(sentences, 1):
        words = re.findall(r"[A-Za-z0-9'-]+", sent)
        if len(words) > max_words:
            issues.append({
                "rule": "SENTENCE_LENGTH",
                "sentence": idx,
                "words": len(words),
                "limit": max_words,
            })
        lower = sent.lower()
        for bad, repl in UNAPPROVED_REPLACEMENTS.items():
            if re.search(rf"\b{re.escape(bad)}\b", lower):
                issues.append({
                    "rule": "UNAPPROVED_WORD",
                    "sentence": idx,
                    "word": bad,
                    "replace_with": repl,
                })

    missing_facts = []
    if source_text:
        src_tokens = set(TOKEN_RE.findall(source_text))
        dst_tokens = set(TOKEN_RE.findall(text))
        missing_facts = sorted(src_tokens - dst_tokens)
        if missing_facts:
            issues.append({"rule": "FACT_COVERAGE_LOSS", "missing_facts": missing_facts})

    return {
        "ok": len(issues) == 0,
        "mode": mode,
        "sentence_count": len(sentences),
        "issue_count": len(issues),
        "issues": issues,
        "missing_facts": missing_facts,
    }


def run_self_tests():
    # Positive control: exact approved procedural sentence from ASD-STE100 diagram
    approved = "Make sure that the hydraulic reservoir is full before you start the operation."
    pos = lint_text(approved, mode="procedural")
    pos_ok = pos["ok"] and pos["issue_count"] == 0

    # Negative control 1: unapproved sentence from ASD-STE100 diagram + AI slop
    unapproved = (
        "It is imperative that the operator ensures the hydraulic reservoir is replenished "
        "prior to commencing operation and utilizes this holistic workflow in order to leverage speed."
    )
    neg1 = lint_text(unapproved, mode="procedural")
    caught_words = {i["word"] for i in neg1["issues"] if i["rule"] == "UNAPPROVED_WORD"}
    expected_bad = {"ensures", "replenished", "prior to", "commencing", "utilizes", "holistic", "in order to", "leverage"}
    caught_len = any(i["rule"] == "SENTENCE_LENGTH" for i in neg1["issues"])
    neg1_ok = (not neg1["ok"]) and expected_bad.issubset(caught_words) and caught_len

    # Negative control 2: anti-shortening loophole (dropping a key fact/port/spec)
    src = "Follow ASD-STE100 on port 3456 with a 20 word limit."
    bad_rewrite = "Follow ASD-STE100 with a 20 word limit."
    neg2 = lint_text(bad_rewrite, mode="procedural", source_text=src)
    neg2_ok = (not neg2["ok"]) and ("3456" in neg2["missing_facts"])

    return {
        "ok": pos_ok and neg1_ok and neg2_ok,
        "positive_control": {"ok": pos_ok, "issues": pos["issue_count"]},
        "negative_control_ste_violations": {
            "ok": neg1_ok,
            "caught_words": sorted(caught_words),
            "caught_length_overflow": caught_len,
        },
        "negative_control_fact_loss": {
            "ok": neg2_ok,
            "missing_facts": neg2["missing_facts"],
        },
    }


def main():
    args = sys.argv[1:]
    if "--self-test" in args or not args:
        res = run_self_tests()
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["ok"] else 1)

    mode = "descriptive" if "--descriptive" in args else "procedural"
    file_args = [a for a in args if not a.startswith("--")]
    text = open(file_args[0], encoding="utf-8").read()
    res = lint_text(text, mode=mode)
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
