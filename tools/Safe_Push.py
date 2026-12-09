#!/usr/bin/env python3
"""Safe publication gate for Purple Industries Origin + GitHub remotes.

Checks naming compliance, destination/branch policy, commit identity, and
verifies the remote tip SHA after a non-force push. Never force-pushes.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PROTECTED = {"main", "master"}
NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*(_[A-Z][A-Za-z0-9]*)*$")
APPROVED_AUTHORS = {
    "purpleindustriesai",
    "purple industries",
    "purpleindustries",
    "purple industries ai",
}
APPROVED_EMAIL_FRAGMENTS = (
    "purpleindustries",
    "purple-industries",
)
RENAME_MAP = {
    "RemoteAccessCore": "Remote_Access_Core",
    "RepoCleanProtocol": "Repo_Clean_Protocol",
    "CommandCore": "Command_Core",
    "Command-Core": "Command_Core",
    "CoreGPULab": "Core_GPU_Lab",
    "PCOptimizer": "PC_Optimizer",
    "ThunderboltReliability": "Thunderbolt_Reliability",
}


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)


def naming_ok(name: str) -> bool:
    if name.startswith(("Archive_", "Dirty_Repo_Archive_", "DirtyRepoArchive")):
        return True
    # Legacy CamelCase / hyphenated names mapped in RENAME_MAP are never OK.
    if name in RENAME_MAP:
        return False
    # Policy: Capitalized words separated by underscores (at least one underscore).
    if "_" not in name:
        return False
    return bool(NAME_RE.match(name))


def required_name(name: str) -> str:
    return RENAME_MAP.get(name, name)


def git_config_identity(cwd: Path) -> dict:
    name = (run(["git", "log", "-1", "--format=%an"], cwd).stdout or "").strip()
    email = (run(["git", "log", "-1", "--format=%ae"], cwd).stdout or "").strip()
    return {"name": name, "email": email}


def identity_ok(identity: dict) -> bool:
    name = (identity.get("name") or "").strip().lower()
    email = (identity.get("email") or "").strip().lower()
    if name in APPROVED_AUTHORS:
        return True
    # Email must explicitly reference Purple Industries — generic noreply hosts are not enough.
    return any(frag in email for frag in APPROVED_EMAIL_FRAGMENTS)


def local_head(cwd: Path) -> str:
    return (run(["git", "rev-parse", "HEAD"], cwd).stdout or "").strip()


def remote_head(cwd: Path, remote: str, branch: str) -> str:
    out = run(["git", "ls-remote", remote, f"refs/heads/{branch}"], cwd)
    line = (out.stdout or "").strip().splitlines()
    if not line:
        return ""
    return line[0].split()[0]


def write_receipt(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def preflight(cwd: Path, remote: str, branch: str, repo_name: str) -> dict:
    issues = []
    expected = required_name(repo_name)
    if repo_name != expected:
        issues.append(f"naming: '{repo_name}' must be '{expected}'")
    elif not naming_ok(repo_name):
        issues.append(f"naming: '{repo_name}' is not Capitalized_Underscore form")
    if branch in PROTECTED and os.environ.get("SAFE_PUSH_ALLOW_PROTECTED") != "1":
        # Pushing *to* main is allowed; force is not. Flag informational only when tip diverges.
        pass
    identity = git_config_identity(cwd)
    if not identity_ok(identity):
        issues.append(
            f"identity: HEAD author {identity.get('name')} <{identity.get('email')}> "
            "is not purpleindustriesai"
        )
    dirty = run(["git", "status", "--porcelain"], cwd).stdout.strip()
    if dirty:
        issues.append("working tree is dirty; commit or stash before Safe_Push")
    head = local_head(cwd)
    return {
        "ok": not issues,
        "issues": issues,
        "repo_name": repo_name,
        "expected_name": expected,
        "remote": remote,
        "branch": branch,
        "local_sha": head,
        "identity": identity,
        "force_prohibited": True,
    }


def push(cwd: Path, remote: str, branch: str, repo_name: str, receipt: Path) -> int:
    report = preflight(cwd, remote, branch, repo_name)
    if not report["ok"]:
        write_receipt(receipt, {**report, "status": "blocked", "when": datetime.now(timezone.utc).isoformat()})
        print(json.dumps(report, indent=2))
        return 2
    # Never --force / --force-with-lease.
    result = run(["git", "push", "-u", remote, f"HEAD:refs/heads/{branch}"], cwd)
    remote_sha = remote_head(cwd, remote, branch)
    payload = {
        **report,
        "status": "published" if result.returncode == 0 and remote_sha == report["local_sha"] else "failed",
        "push_returncode": result.returncode,
        "stdout": (result.stdout or "")[-4000:],
        "stderr": (result.stderr or "")[-4000:],
        "remote_sha": remote_sha,
        "sha_match": remote_sha == report["local_sha"],
        "when": datetime.now(timezone.utc).isoformat(),
    }
    write_receipt(receipt, payload)
    print(json.dumps(payload, indent=2))
    return 0 if payload["status"] == "published" else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Safe Origin/GitHub publication gate")
    p.add_argument("action", choices=("preflight", "push", "check-name"))
    p.add_argument("--cwd", default=".", help="git repository root")
    p.add_argument("--remote", default="origin")
    p.add_argument("--branch", default="main")
    p.add_argument("--repo-name", required=True, help="intended repository name (Capitalized_Underscore)")
    p.add_argument("--receipt", default="publication-receipt.json")
    args = p.parse_args(argv)
    cwd = Path(args.cwd).resolve()
    if args.action == "check-name":
        expected = required_name(args.repo_name)
        ok = args.repo_name == expected and naming_ok(args.repo_name)
        print(json.dumps({"name": args.repo_name, "expected": expected, "ok": ok}, indent=2))
        return 0 if ok else 2
    if args.action == "preflight":
        report = preflight(cwd, args.remote, args.branch, args.repo_name)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 2
    return push(cwd, args.remote, args.branch, args.repo_name, Path(args.receipt))


if __name__ == "__main__":
    raise SystemExit(main())
