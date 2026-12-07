#!/usr/bin/env python3
"""Deterministic environment & capability probe for setup-pstack in Gemini Web."""
import json, os, platform, shutil, sqlite3, subprocess, urllib.request

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"


def cmd_ver(cmd):
    path = shutil.which(cmd[0])
    if not path:
        return {"present": False}
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=5).decode("utf-8", "replace").strip().splitlines()
        return {"present": True, "path": path, "version": out[0] if out else ""}
    except Exception as e:
        return {"present": True, "path": path, "error": str(e)}


def has_passwordless_apt():
    try:
        p = subprocess.run(["sudo", "-n", "-l"], capture_output=True, text=True, timeout=5)
        return p.returncode == 0 and "/usr/bin/apt-get" in p.stdout
    except Exception:
        return False


def is_ephemeral_rootfs():
    try:
        p = subprocess.run(["df", "-T", "/"], capture_output=True, text=True, timeout=5)
        return p.returncode == 0 and "overlay" in p.stdout
    except Exception:
        return False


def net_probe(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
        with urllib.request.urlopen(req, timeout=8) as r:
            return {"reachable": True, "status": r.status}
    except Exception as e:
        return {"reachable": False, "error": str(e)}


report = {
    "platform": {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "ephemeral_rootfs": is_ephemeral_rootfs(),
        "passwordless_apt": has_passwordless_apt(),
    },
    "required": {
        "python3": cmd_ver(["python3", "--version"]),
        "node": cmd_ver(["node", "--version"]),
        "npm": cmd_ver(["npm", "--version"]),
        "git": cmd_ver(["git", "--version"]),
        "curl": cmd_ver(["curl", "--version"]),
    },
    "native_fallbacks": {
        "python_sqlite3": {"present": True, "version": sqlite3.sqlite_version},
        "grep": cmd_ver(["grep", "--version"]),
        "find": cmd_ver(["find", "--version"]),
        "awk": cmd_ver(["awk", "-W", "version"]),
        "jq": cmd_ver(["jq", "--version"]),
    },
    "optional_apt": {
        "rg": {**cmd_ver(["rg", "--version"]), "apt_package": "ripgrep"},
        "sqlite3": {**cmd_ver(["sqlite3", "--version"]), "apt_package": "sqlite3"},
    },
    "non_applicable_in_gemini_web": {
        "bun": {"reason": "Use node for bundled JS scripts"},
        "gh": {"reason": "Never store GitHub tokens in sandbox; use @Mcp Typescript Server On Vercel or read-only curl"},
    },
    "network": {
        "github_api": net_probe("https://api.github.com"),
    },
}
print(json.dumps(report, indent=2))
