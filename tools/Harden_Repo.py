#!/usr/bin/env python3
"""Check, and optionally apply, the GitHub settings of a public repository.

Enforced (a failure makes the exit code 1):
  secret scanning on, push protection on, private vulnerability reporting on,
  wiki off, projects off, GitHub Actions off, no forks, the owner is the only collaborator.
Secret scanning, push protection and private vulnerability reporting are free only for public
repositories, so on a private repository they are reported but not enforced. Run the tool again
after the repository is public.
Asserted only, never changed: visibility (use --expect-visibility).

Without --apply nothing is changed. A change is sent as a JSON body through `gh api --input -`
(never `-f`, which turns a boolean into a string and fails with 422).

Usage: python Harden_Repo.py <owner>/<repo> [--expect-visibility public|private] [--apply]
Needs the GitHub CLI signed in to the owner account. Exit code: 0 all enforced checks pass,
1 a check fails, 2 bad usage.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from typing import Callable, NamedTuple

SLUG_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+")


class ApiError(RuntimeError):
    pass


class Check(NamedTuple):
    name: str
    expected: str
    actual: str
    ok: bool
    enforced: bool = True


def gh_api(method: str, path: str, body: dict | None = None):
    """Call `gh api`. A body goes in as JSON on stdin."""
    command = ["gh", "api", "-X", method, path]
    if body is not None:
        command += ["--input", "-"]
    done = subprocess.run(command, input=json.dumps(body) if body is not None else None, text=True, capture_output=True, timeout=60)
    if done.returncode != 0:
        raise ApiError(f"{method} {path} failed: {(done.stderr or '').strip()[:200]}")
    return json.loads(done.stdout) if done.stdout.strip() else {}


def _status(repo: dict, feature: str) -> str:
    return str(((repo.get("security_and_analysis") or {}).get(feature) or {}).get("status", "unknown"))


def check(owner: str, name: str, api: Callable = None, expect_visibility: str | None = None) -> list[Check]:
    api = api or gh_api
    base = f"repos/{owner}/{name}"
    repo = api("GET", base)

    def optional(path: str, key: str):
        try:
            return api("GET", f"{base}/{path}").get(key)
        except ApiError:
            return None

    pvr = optional("private-vulnerability-reporting", "enabled")
    actions = optional("actions/permissions", "enabled")
    try:
        collaborators = [c.get("login", "") for c in api("GET", f"{base}/collaborators")]
    except ApiError:
        collaborators = None
    public = repo.get("visibility") == "public"
    rows = [
        Check("secret_scanning", "enabled", _status(repo, "secret_scanning"), _status(repo, "secret_scanning") == "enabled", public),
        Check("push_protection", "enabled", _status(repo, "secret_scanning_push_protection"), _status(repo, "secret_scanning_push_protection") == "enabled", public),
        Check("private_vulnerability_reporting", "on", str(pvr), pvr is True, public),
        Check("wiki_off", "off", str(repo.get("has_wiki")), repo.get("has_wiki") is False),
        Check("projects_off", "off", str(repo.get("has_projects")), repo.get("has_projects") is False),
        Check("actions_off", "off", str(actions), actions is False),
        Check("no_forks", "0", str(repo.get("forks_count")), repo.get("forks_count") == 0),
        Check("only_owner_collaborator", owner, ",".join(collaborators) if collaborators is not None else "unknown",
              collaborators is not None and [c.lower() for c in collaborators] == [owner.lower()]),
    ]
    if expect_visibility:
        rows.insert(0, Check("visibility", expect_visibility, str(repo.get("visibility")), repo.get("visibility") == expect_visibility))
    return rows


def apply(owner: str, name: str, api: Callable = None, expect_visibility: str | None = None) -> list[Check]:
    """Fix what can be fixed, then check again. Visibility, forks and collaborators are never changed."""
    api = api or gh_api
    base = f"repos/{owner}/{name}"
    failing = {c.name: c for c in check(owner, name, api, expect_visibility) if not c.ok}
    # Each change is its own call: a setting that the plan refuses must not stop the others.
    # The check below shows what is still wrong.
    steps: list[tuple[str, str, dict | None]] = []
    if "wiki_off" in failing or "projects_off" in failing:
        steps.append(("PATCH", base, {**({"has_wiki": False} if "wiki_off" in failing else {}),
                                      **({"has_projects": False} if "projects_off" in failing else {})}))
    # Secret scanning needs a public repository on a free plan: only ask for it when it is enforced.
    if "secret_scanning" in failing and failing["secret_scanning"].enforced:
        steps.append(("PATCH", base, {"security_and_analysis": {"secret_scanning": {"status": "enabled"}}}))
    if "push_protection" in failing and failing["push_protection"].enforced:
        steps.append(("PATCH", base, {"security_and_analysis": {"secret_scanning_push_protection": {"status": "enabled"}}}))
    if "private_vulnerability_reporting" in failing and failing["private_vulnerability_reporting"].enforced:
        steps.append(("PUT", f"{base}/private-vulnerability-reporting", None))
    if "actions_off" in failing:
        steps.append(("PUT", f"{base}/actions/permissions", {"enabled": False}))
    for method, path, body in steps:
        try:
            api(method, path, body) if body is not None else api(method, path)
        except ApiError:
            pass
    return check(owner, name, api, expect_visibility)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check or apply GitHub hardening for one repository")
    parser.add_argument("slug", help="<owner>/<repo>")
    parser.add_argument("--expect-visibility", choices=("public", "private"))
    parser.add_argument("--apply", action="store_true", help="change the settings that fail")
    args = parser.parse_args(argv)
    if not SLUG_RE.fullmatch(args.slug):
        print("error: give the repository as <owner>/<repo>", file=sys.stderr)
        return 2
    owner, name = args.slug.split("/", 1)
    try:
        rows = (apply if args.apply else check)(owner, name, gh_api, args.expect_visibility)
    except ApiError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for row in rows:
        label = "ok  " if row.ok else ("FAIL" if row.enforced else "skip")  # skip: not enforced for this visibility
        print(f"{label}\t{row.name}\texpected {row.expected}\tactual {row.actual}")
    return 0 if all(r.ok for r in rows if r.enforced) else 1


if __name__ == "__main__":
    raise SystemExit(main())
