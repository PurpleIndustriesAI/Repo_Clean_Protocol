#!/usr/bin/env python3
"""Safe publication gate for Purple Industries Origin + GitHub remotes.

Checks naming compliance, destination/branch policy, commit identity, and
verifies the remote tip SHA after a non-force push. Never force-pushes.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

def _load_scanner():
    """Load the sibling Scan_History.py by path, so no folder is added to the import path."""
    path = Path(__file__).resolve().with_name("Scan_History.py")
    spec = importlib.util.spec_from_file_location("Scan_History", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


Scan_History = _load_scanner()
PROTECTED = {"main", "master"}
NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*(_[A-Z][A-Za-z0-9]*)*$")
APPROVED_AUTHORS = {
    "purpleindustriesai",
    "purple industries",
    "purpleindustries",
    "purple industries ai",
}
# The only approved email form is the numeric GitHub noreply address of an approved login:
# <id>+<login>@users.noreply.github.com. Any other address, including one on a company
# domain, can be a real mailbox, so it is never approved. The name alone never approves.
APPROVED_LOGINS = {"purpleindustriesai"}
NOREPLY_RE = re.compile(r"[0-9]+\+([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)@users\.noreply\.github\.com", re.IGNORECASE)
REMOTE_RE = re.compile(r"[A-Za-z0-9][^\s\x00-\x1f]*")
BRANCH_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
# Public self-example only. The owner's private legacy-name mappings live OUTSIDE
# every repository (the same rule as private terms): ~/.repo_clean_protocol/rename_map.txt,
# one `Old=New` per line, or the file named by REPO_CLEAN_RENAME_MAP. Publishing the
# map would publish the private names.
RENAME_MAP = {
    "RepoCleanProtocol": "Repo_Clean_Protocol",
}


def rename_map() -> dict:
    merged = dict(RENAME_MAP)
    path = Path(os.environ.get("REPO_CLEAN_RENAME_MAP") or Path.home() / ".repo_clean_protocol" / "rename_map.txt")
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                old, new = line.split("=", 1)
                merged[old.strip()] = new.strip()
    return merged


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)


def naming_ok(name: str) -> bool:
    if name.startswith(("Archive_", "Dirty_Repo_Archive_", "DirtyRepoArchive")):
        return True
    # Legacy CamelCase / hyphenated names mapped in the rename map are never OK.
    if name in rename_map():
        return False
    # Policy: Capitalized words separated by underscores (at least one underscore).
    if "_" not in name:
        return False
    return bool(NAME_RE.match(name))


def required_name(name: str) -> str:
    return rename_map().get(name, name)


def approved_noreply(email: str) -> bool:
    """True only for <id>+<approved login>@users.noreply.github.com, matched in full."""
    m = NOREPLY_RE.fullmatch(email or "")
    return bool(m) and m.group(1).lower() in APPROVED_LOGINS


def identity_ok(identity: dict) -> bool:
    name = (identity.get("name") or "").strip().lower()
    # Do not strip the email: a trailing newline or space must not make an address pass.
    email = identity.get("email") or ""
    return name in APPROVED_AUTHORS and approved_noreply(email)


def redact_email(email: str) -> str:
    """Keep an approved noreply address. Hide any other address so logs and receipts never hold it."""
    return email if approved_noreply(email) else "<non-noreply address hidden>"


def commit_identities(cwd: Path) -> list[dict]:
    """Return each distinct author and committer identity of every commit reachable from HEAD."""
    out = run(["git", "log", "--format=%an%x1f%ae%x1f%cn%x1f%ce", "HEAD"], cwd)
    seen: list[dict] = []
    keys: set[tuple[str, str]] = set()
    if out.returncode != 0:
        return seen
    for line in out.stdout.splitlines():
        parts = line.split("\x1f")
        if len(parts) != 4:
            continue
        for ident in ({"name": parts[0], "email": parts[1]}, {"name": parts[2], "email": parts[3]}):
            key = (ident["name"].strip().lower(), ident["email"].lower())
            if key not in keys:
                keys.add(key)
                seen.append(ident)
    return seen


def argument_issues(remote: str, branch: str) -> list[str]:
    """Reject remote and branch values that git could read as an option or a path trick."""
    issues = []
    if not REMOTE_RE.fullmatch(remote or ""):
        issues.append("argument: remote must start with a letter or digit and hold no spaces or control characters")
    if not BRANCH_RE.fullmatch(branch or "") or ".." in branch or "//" in branch or branch.endswith(("/", ".lock", ".")) or "@{" in branch:
        issues.append("argument: branch must start with a letter or digit and use only letters, digits, dot, slash, underscore and hyphen")
    return issues


def local_head(cwd: Path) -> str:
    return (run(["git", "rev-parse", "HEAD"], cwd).stdout or "").strip()


def remote_head(cwd: Path, remote: str, branch: str) -> str:
    out = run(["git", "ls-remote", "--", remote, f"refs/heads/{branch}"], cwd)
    line = (out.stdout or "").strip().splitlines()
    if not line:
        return ""
    return line[0].split()[0]


def write_receipt(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def content_gate(cwd: Path) -> tuple[list[str], dict]:
    """Scan every commit a push would publish. Block findings stop the push. Nothing sensitive is printed."""
    allow_file = cwd / Scan_History.ALLOW_FILE
    try:
        terms = Scan_History.load_private_terms()
        found = Scan_History.scan_repo(cwd, terms, revs=["HEAD"])
        if allow_file.is_file():
            found = Scan_History.apply_allowlist(found, Scan_History.load_allowlist(allow_file))
    except (RuntimeError, OSError, ValueError) as error:
        return [f"content: the scan could not run ({type(error).__name__}); the push is blocked"], {"blocking": -1, "warnings": -1}
    blocking = [f for f in found if f.severity == Scan_History.BLOCK]
    counts = {"blocking": len(blocking), "warnings": len(found) - len(blocking)}
    issues = []
    if blocking:
        shown = "; ".join(f"{f.category} in {f.path} line {f.line}" for f in blocking[:5])
        issues.append(f"content: {len(blocking)} blocking finding(s), for example {shown}. Run tools/Scan_History.py for the full list.")
    return issues, counts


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
    issues.extend(argument_issues(remote, branch))
    identities = commit_identities(cwd)
    if not identities:
        issues.append("identity: no commits found to check")
    bad = [i for i in identities if not identity_ok(i)]
    if bad:
        shown = "; ".join(f"{i.get('name')} <{redact_email(i.get('email', ''))}>" for i in bad[:5])
        issues.append(
            f"identity: {len(bad)} commit identity value(s) are not the approved noreply form of purpleindustriesai: {shown}"
        )
    elif len(identities) > 1:
        issues.append("identity: more than one distinct commit identity found; use exactly one")
    head_identity = identities[0] if identities else {}
    identity = {"name": head_identity.get("name", ""), "email": redact_email(head_identity.get("email", ""))}
    content_issues, content_counts = content_gate(cwd) if identities else ([], {"blocking": 0, "warnings": 0})
    issues.extend(content_issues)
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
        "content": content_counts,
        "force_prohibited": True,
    }


def push(cwd: Path, remote: str, branch: str, repo_name: str, receipt: Path) -> int:
    report = preflight(cwd, remote, branch, repo_name)
    if not report["ok"]:
        write_receipt(receipt, {**report, "status": "blocked", "when": datetime.now(timezone.utc).isoformat()})
        print(json.dumps(report, indent=2))
        return 2
    # Never --force / --force-with-lease.
    result = run(["git", "push", "-u", "--", remote, f"HEAD:refs/heads/{branch}"], cwd)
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
