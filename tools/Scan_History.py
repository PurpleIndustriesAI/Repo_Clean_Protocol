#!/usr/bin/env python3
"""Read only scan for personal data and secrets in a Git repository.

Scans every file of every commit (deleted files too), every commit message and every
author and committer identity. It can also scan a working tree. It never runs code from
the repository, it only reads Git objects and files.

Findings have a severity:
  block  a real looking email address, a secret, a personal user path, a commit identity
         that is not a GitHub noreply address, or a private term from your own list.
  warn   an address like number, a drive path, a hardware make or model, a host name, a
         high entropy string, or metadata in a binary file. Read each one.

Private terms (names of your own machines, drives, people) belong in a file OUTSIDE every
repository: one literal per line, or `re:<regex>`. The default place is
~/.repo_clean_protocol/private_terms.txt, or the file named by REPO_CLEAN_PRIVATE_TERMS or
--terms. The output never prints a private term, a secret or a local part of an address.

Usage: python Scan_History.py <repo> [--worktree] [--terms FILE] [--fail-on block|warn|never] [--json]
Exit code: 0 ok, 1 findings at or above --fail-on, 2 bad usage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator, NamedTuple

TERMS_ENV = "REPO_CLEAN_PRIVATE_TERMS"
BLOCK = "block"
WARN = "warn"


class Finding(NamedTuple):
    severity: str
    category: str
    path: str
    line: int
    evidence: str
    fingerprint: str = ""  # hash of the category and the line text, used by the reviewed allowlist


NOREPLY_RE = re.compile(r"[0-9]+\+[A-Za-z0-9-]+@users\.noreply\.github\.com", re.IGNORECASE)
PLACEHOLDER = re.compile(r"<[A-Za-z_ ]+>|\.\.\.|xxxx|YOUR_|example|placeholder|REDACTED|\$\{|\{\{", re.IGNORECASE)

PATTERNS = {
    "email": (BLOCK, re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    "secret_token": (BLOCK, re.compile(
        r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_\-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9\-]{10,}|"
        r"AIza[0-9A-Za-z_\-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}|"
        r"(?:api[_\-]?key|secret|token|passwd|password|authorization|bearer)\s*[:=]\s*[\"']?[A-Za-z0-9_\-/+=.]{16,}", re.IGNORECASE)),
    "credential_url": (BLOCK, re.compile(r"[a-z]+://[^/\s:@]+:[^/\s@]+@[^/\s]+", re.IGNORECASE)),
    "windows_user_path": (BLOCK, re.compile(
        r"[A-Za-z]:[\\/]+Users[\\/]+(?!<|%|\$|\{|Public\b|Default\b|All Users|USERNAME|YOU\b|you\b|user\b|User\b|owner\b|name\b|example\b|me\b)[^\\/\s\"'`<>|*?]+")),
    "unix_user_path": (BLOCK, re.compile(r"(?:/Users|/home)/(?!<|\$|\{|user\b|you\b|USER|name\b|owner\b|runner\b|node\b|app\b|example\b)[A-Za-z0-9._\-]+")),
    "mac": (BLOCK, re.compile(r"(?<![\w:\-])(?:[0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}(?![\w:\-])")),
    "ipv4": (WARN, re.compile(r"(?<![\w.])(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?![\w.])")),
    "ipv6": (WARN, re.compile(r"(?<![\w:])(?:[0-9a-fA-F]{1,4}:){4,7}[0-9a-fA-F]{1,4}(?![\w:])")),
    "phone": (WARN, re.compile(r"(?<![\w.])(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?![\w.])")),
    "drive_path": (WARN, re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/](?!Users)[A-Za-z0-9 _.\-]+[\\/][^\s\"'`<>|*?]*")),
    "host_or_net_name": (WARN, re.compile(r"\b(?!Path\.|os\.)[\w\-]+\.(?:local|lan|home|internal|ts\.net|tailscale\.net)\b(?!\s*[(\[/])|\bSSID\b|\btailnet\b", re.IGNORECASE)),
    "hardware_make_model": (WARN, re.compile(
        r"\b(?:TP[\- ]?Link|Netgear|Asus(?:tek)?|Ubiquiti|UniFi|Cisco|Linksys|Aorus|Gigabyte|Reolink|Bambu|Insta360|Thunderbolt \d|RTX\s?\d{4}|"
        r"GTX\s?\d{3,4}|RX\s?\d{4}|Ryzen\s?\d|Core i[3579]-\d+|Pixel \d|Galaxy S\d|iPhone \d+)\b", re.IGNORECASE)),
}
SAFE_EMAIL = re.compile(r"noreply|@example\.(?:com|org|net)|\.example$|\.invalid$|\.test$|\.localhost$|@\d|@types/|@latest|@next|\.png|\.svg", re.IGNORECASE)
SAFE_IPS = {"127.0.0.1", "0.0.0.0", "255.255.255.255", "255.255.255.0", "1.1.1.1", "8.8.8.8"}
DOC_IP_PREFIXES = ("127.", "0.", "192.0.2.", "198.51.100.", "203.0.113.")  # loopback and the RFC 5737 documentation ranges
BINARY_SUFFIX = re.compile(r"\.(png|ico|jpe?g|gif|webp|zip|gz|exe|dll|woff2?|pdf)$", re.IGNORECASE)
LOCK_FILE = re.compile(r"(?:\.lock|lock\.ya?ml|lock\.json)$", re.IGNORECASE)


ALLOW_FILE = ".repo_clean_allow.json"
NEVER_ALLOW = {"private_term", "commit_identity"}


def fingerprint(category: str, line: str) -> str:
    return hashlib.sha256(f"{category}\n{line.strip()}".encode("utf-8")).hexdigest()[:16]


def load_allowlist(path: str | Path) -> set[tuple[str, str]]:
    """Reviewed false positives: {"allow": [{"category", "fingerprint", "reason"}]}. A reason is required."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        entries = data["allow"]
        allowed = set()
        for entry in entries:
            if not str(entry["reason"]).strip():
                raise ValueError("every allowlist entry needs a reason")
            allowed.add((str(entry["category"]), str(entry["fingerprint"])))
        return allowed
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ValueError(f"the allowlist {Path(path).name} is not valid: {error}") from None


def apply_allowlist(found: list[Finding], allowed: set[tuple[str, str]]) -> list[Finding]:
    """Drop findings whose category and line fingerprint were reviewed. Identities and private terms stay."""
    return [f for f in found if f.category in NEVER_ALLOW or not f.fingerprint or (f.category, f.fingerprint) not in allowed]


def default_terms_path() -> Path:
    return Path.home() / ".repo_clean_protocol" / "private_terms.txt"


def load_private_terms(path: str | Path | None = None) -> list[re.Pattern]:
    """Compile the private terms. A missing file means no private terms."""
    chosen = Path(path) if path else Path(os.environ.get(TERMS_ENV) or default_terms_path())
    if not chosen.is_file():
        return []
    terms = []
    for raw in chosen.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        terms.append(re.compile(line[3:] if line.startswith("re:") else re.escape(line), re.IGNORECASE))
    return terms


def entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = {c: text.count(c) for c in set(text)}
    return -sum((n / len(text)) * math.log2(n / len(text)) for n in counts.values())


def hide(category: str, hit: str) -> str:
    """What may be printed about a hit. Never a secret, a private term or the local part of an address."""
    if category == "email":
        return "***@" + hit.rsplit("@", 1)[-1]
    if category in ("secret_token", "credential_url", "high_entropy_string"):
        return f"<{category} {len(hit)} chars>"
    if category in ("private_term", "commit_identity"):
        return "<hidden>"
    return hit[:120]


def scan_text(path: str, text: str, terms: list[re.Pattern] | None = None) -> list[Finding]:
    found: list[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > 4000 and LOCK_FILE.search(path.split("@")[0]):
            continue
        for category, (severity, pattern) in PATTERNS.items():
            for match in pattern.finditer(line):
                hit = match.group(0)
                if category == "email" and SAFE_EMAIL.search(hit):
                    continue
                if category == "ipv4" and (hit in SAFE_IPS or hit.startswith(DOC_IP_PREFIXES)):
                    continue
                if category in ("secret_token", "credential_url") and PLACEHOLDER.search(hit):
                    continue
                found.append(Finding(severity, category, path, number, hide(category, hit), fingerprint(category, line)))
        for token in re.findall(r"[A-Za-z0-9+/_\-]{40,}={0,2}", line):
            if "integrity" in line or "sha512-" in line or "sha256" in line.lower() or token.startswith(("sha", "http")):
                continue
            if entropy(token) > 4.6 and "/" not in token and "\\" not in token and not PLACEHOLDER.search(token):
                found.append(Finding(WARN, "high_entropy_string", path, number, hide("high_entropy_string", token), fingerprint("high_entropy_string", line)))
        for term in terms or []:
            if term.search(line):
                found.append(Finding(BLOCK, "private_term", path, number, hide("private_term", ""), fingerprint("private_term", line)))
    return found


def scan_binary(path: str, data: bytes) -> list[Finding]:
    found: list[Finding] = []
    for run in re.finditer(rb"[\x20-\x7e]{6,}", data):
        text = run.group(0).decode("ascii", "replace")
        for category in ("email", "windows_user_path", "unix_user_path", "secret_token", "mac"):
            severity, pattern = PATTERNS[category]
            for match in pattern.finditer(text):
                if category == "email" and SAFE_EMAIL.search(match.group(0)):
                    continue
                found.append(Finding(severity, category, path, 0, hide(category, match.group(0))))
    for marker in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"Exif", b"<x:xmpmeta"):
        if marker in data:
            found.append(Finding(WARN, "binary_metadata", path, 0, marker.decode()))
    return found


def is_binary(path: str, data: bytes) -> bool:
    return bool(BINARY_SUFFIX.search(path)) or b"\0" in data[:2048]


def git(repo: Path, *args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=300)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed")
    return done.stdout


def iter_blobs(repo: Path, commits: list[str]) -> Iterator[tuple[str, str, str]]:
    """Yield (path, commit, blob sha) once per distinct file content."""
    seen: set[tuple[str, str]] = set()
    for commit in commits:
        for row in git(repo, "ls-tree", "-r", "-z", commit).split(b"\0"):
            if not row:
                continue
            meta, _, name = row.partition(b"\t")
            sha = meta.split()[2].decode()
            path = name.decode("utf-8", "replace")
            if (sha, path) not in seen:
                seen.add((sha, path))
                yield path, commit, sha


def scan_repo(repo: str | Path, terms: list[re.Pattern] | None = None, revs: list[str] | None = None) -> list[Finding]:
    """Scan the commits reachable from `revs` (default: every ref): files, messages, identities."""
    repo = Path(repo)
    commits = git(repo, "rev-list", *(revs or ["--all"])).decode().split()
    found: list[Finding] = []
    for path, commit, sha in iter_blobs(repo, commits):
        data = git(repo, "cat-file", "blob", sha)
        tag = f"{path}@{commit[:7]}"
        found += scan_binary(tag, data) if is_binary(path, data) else scan_text(tag, data.decode("utf-8", "replace"), terms)
    for commit in commits:
        meta = git(repo, "show", "-s", "--format=%an%x1f%ae%x1f%cn%x1f%ce%x1e%B", commit).decode("utf-8", "replace")
        head, _, message = meta.partition("\x1e")
        names_and_emails = head.split("\x1f")
        if len(names_and_emails) == 4:
            for email in (names_and_emails[1], names_and_emails[3]):
                if not NOREPLY_RE.fullmatch(email.strip()):
                    found.append(Finding(BLOCK, "commit_identity", f"commit identity@{commit[:7]}", 0, hide("commit_identity", email)))
        found += scan_text(f"commit message@{commit[:7]}", message, terms)
    return found


def scan_tree(root: str | Path, terms: list[re.Pattern] | None = None) -> list[Finding]:
    """Scan the files of a working tree, skipping the .git folder."""
    root = Path(root)
    found: list[Finding] = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            full = Path(base) / name
            relative = full.relative_to(root).as_posix()
            data = full.read_bytes()
            found += scan_binary(relative, data) if is_binary(relative, data) else scan_text(relative, data.decode("utf-8", "replace"), terms)
    return found


def summary(found: list[Finding]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in found:
        key = f"{item.severity}:{item.category}"
        counts[key] = counts.get(key, 0) + 1
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read only scan of a Git repository for personal data and secrets")
    parser.add_argument("repo", help="repository or working tree")
    parser.add_argument("--worktree", action="store_true", help="scan the files on disk instead of the history")
    parser.add_argument("--terms", help="file of private terms, kept outside every repository")
    parser.add_argument("--fail-on", choices=("block", "warn", "never"), default="block")
    parser.add_argument("--allow", help=f"reviewed false positives (default: {ALLOW_FILE} in the repository folder)")
    parser.add_argument("--suggest-allow", action="store_true", help="print allowlist entries for the blocking findings, to review")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    target = Path(args.repo)
    if not target.is_dir():
        print("error: the repository folder does not exist", file=sys.stderr)
        return 2
    try:
        terms = load_private_terms(args.terms)
        found = scan_tree(target, terms) if args.worktree else scan_repo(target, terms)
        allow_path = Path(args.allow) if args.allow else target / ALLOW_FILE
        if allow_path.is_file():
            found = apply_allowlist(found, load_allowlist(allow_path))
        elif args.allow:
            raise ValueError("the allowlist file does not exist")
    except (RuntimeError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.suggest_allow:
        entries = sorted({(f.category, f.fingerprint) for f in found if f.severity == BLOCK and f.category not in NEVER_ALLOW and f.fingerprint})
        print(json.dumps({"allow": [{"category": c, "fingerprint": fp, "reason": ""} for c, fp in entries]}, indent=2))
        return 0
    if args.json:
        print(json.dumps({"summary": summary(found), "findings": [f._asdict() for f in found]}, indent=2))
    else:
        for item in found:
            print("\t".join(str(x) for x in item))
        print(f"# findings: {summary(found) or 'none'}; private terms loaded: {len(terms)}", file=sys.stderr)
    blocking = any(f.severity == BLOCK for f in found)
    if args.fail_on == "never":
        return 0
    return 1 if blocking or (args.fail_on == "warn" and found) else 0


if __name__ == "__main__":
    raise SystemExit(main())
