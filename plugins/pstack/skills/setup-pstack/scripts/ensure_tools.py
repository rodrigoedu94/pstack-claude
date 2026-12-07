#!/usr/bin/env python3
"""Idempotent, allowlisted on-demand apt installer for ephemeral Gemini Web sessions."""
import json, shutil, subprocess, sys

ALLOWLIST = {
    "rg": "ripgrep",
    "sqlite3": "sqlite3",
}


def main(args):
    dry_run = False
    requested = []
    for arg in args:
        if arg == "--dry-run":
            dry_run = True
        else:
            requested.append(arg)

    if not requested:
        print(json.dumps({"status": "error", "usage": "ensure_tools.py [--dry-run] <rg|sqlite3> [...]"}))
        sys.exit(2)

    invalid = [t for t in requested if t not in ALLOWLIST]
    if invalid:
        print(json.dumps({"status": "error", "invalid_tools": invalid, "allowed": sorted(ALLOWLIST.keys())}))
        sys.exit(2)

    missing = [t for t in requested if not shutil.which(t)]
    if not missing:
        print(json.dumps({"status": "already_satisfied", "tools": {t: shutil.which(t) for t in requested}}))
        return

    pkgs = sorted({ALLOWLIST[t] for t in missing})
    if dry_run:
        print(json.dumps({"status": "dry_run", "missing_tools": missing, "would_install_packages": pkgs}))
        return

    subprocess.run(["sudo", "-n", "apt-get", "update", "-qq"], check=True)
    subprocess.run(["sudo", "-n", "apt-get", "install", "-y", "-qq", *pkgs], check=True)

    resolved = {t: shutil.which(t) for t in requested}
    still_missing = [t for t, path in resolved.items() if not path]
    if still_missing:
        print(json.dumps({"status": "failed", "still_missing": still_missing}))
        sys.exit(1)

    print(json.dumps({"status": "installed", "installed_packages": pkgs, "tools": resolved}))


if __name__ == "__main__":
    main(sys.argv[1:])
