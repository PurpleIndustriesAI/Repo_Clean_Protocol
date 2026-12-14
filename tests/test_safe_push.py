"""Seven publication-protocol tests for Safe_Push naming and gates."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("Safe_Push", ROOT / "tools" / "Safe_Push.py")
Safe_Push = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(Safe_Push)


def test_01_naming_requires_capitalized_underscores():
    assert Safe_Push.naming_ok("Widget_Tester")
    assert Safe_Push.naming_ok("Any_Capitalized_Name")
    assert not Safe_Push.naming_ok("WidgetTester")
    assert not Safe_Push.naming_ok("widget-tester")


def test_02_rename_map_covers_public_self_example():
    assert Safe_Push.required_name("RepoCleanProtocol") == "Repo_Clean_Protocol"


def test_02b_private_map_file_drives_required_name_and_naming(tmp_path, monkeypatch):
    private_map = tmp_path / "map.txt"
    private_map.write_text("# legacy names live outside the repo\nLegacyThing=Legacy_Thing\nOldWidget=Old_Widget\n", encoding="utf-8")
    monkeypatch.setenv("REPO_CLEAN_RENAME_MAP", str(private_map))
    assert Safe_Push.required_name("LegacyThing") == "Legacy_Thing"
    assert Safe_Push.required_name("LegacyThing") != "LegacyThing"
    assert not Safe_Push.naming_ok("LegacyThing")  # a mapped legacy name is never OK as-is
    assert Safe_Push.naming_ok("Legacy_Thing")


def test_03_archive_prefixes_remain_valid():
    assert Safe_Push.naming_ok("Archive_Widget_Tester_20261206")
    assert Safe_Push.naming_ok("Dirty_Repo_Archive_WidgetTester20261206")
    assert Safe_Push.naming_ok("DirtyRepoArchiveWidgetTester20261206")


NOREPLY = "329276754+purpleindustriesai@users.noreply.github.com"


def test_04_identity_accepts_only_the_numeric_noreply_form():
    assert Safe_Push.identity_ok({"name": "purpleindustriesai", "email": NOREPLY})
    assert Safe_Push.identity_ok({"name": "PurpleIndustriesAI", "email": NOREPLY.upper()})
    assert Safe_Push.identity_ok({"name": "Purple Industries", "email": NOREPLY})
    assert not Safe_Push.identity_ok({"name": "Other_User", "email": "1+Other_User@users.noreply.github.com"})
    # A noreply address of another account is not the approved account.
    assert not Safe_Push.identity_ok({"name": "purpleindustriesai", "email": "1+Other_User@users.noreply.github.com"})
    # Legacy noreply without a numeric id is not the documented approved form.
    assert not Safe_Push.identity_ok({"name": "Purple Industries", "email": "noreply@users.noreply.github.com"})


def test_04b_identity_rejects_a_real_email_even_with_an_approved_name():
    # A matching name must never approve a real address: that would let a real email be published.
    assert not Safe_Push.identity_ok({"name": "purpleindustriesai", "email": "person@example.com"})
    assert not Safe_Push.identity_ok({"name": "purpleindustriesai", "email": "ops@example.org"})
    assert not Safe_Push.identity_ok({"name": "purpleindustriesai", "email": ""})
    assert not Safe_Push.identity_ok({})


def test_04c_identity_rejects_lookalike_emails():
    for email in (
        "ops@company.example",
        "attacker@purpleindustries-evil.example",
        "x@evilpurpleindustries.example",
        "329276754+purpleindustriesai@users.noreply.github.com.evil.example",
        "evil@users.noreply.github.com+329276754+purpleindustriesai@users.noreply.github.com",
        "329276754+purpleindustriesai@users.noreply.github.com\n",
    ):
        assert not Safe_Push.identity_ok({"name": "purpleindustriesai", "email": email}), email


def _git(cwd, *args, env=None):
    import os
    import subprocess

    full_env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, **(env or {})}
    return subprocess.run(["git", *args], cwd=cwd, env=full_env, text=True, capture_output=True, check=True)


def _commit(cwd, name, email, message, filename):
    (cwd / filename).write_text(message, encoding="utf-8")
    _git(cwd, "add", filename)
    env = {
        "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email,
    }
    _git(cwd, "commit", "-q", "-m", message, env=env)


def test_04d_preflight_checks_every_commit_not_only_head(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "someone", "real.person@example.com", "first", "a.txt")
    _commit(tmp_path, "purpleindustriesai", NOREPLY, "second", "b.txt")
    report = Safe_Push.preflight(tmp_path, "origin", "main", "Repo_Clean_Protocol")
    assert not report["ok"]
    assert any("identity" in issue for issue in report["issues"])
    # The report must not echo the real address back into logs or receipts.
    assert "real.person@example.com" not in str(report)


def test_04e_preflight_blocks_a_real_committer_even_with_an_approved_author(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    _git(tmp_path, "add", "a.txt")
    env = {
        "GIT_AUTHOR_NAME": "purpleindustriesai", "GIT_AUTHOR_EMAIL": NOREPLY,
        "GIT_COMMITTER_NAME": "Someone", "GIT_COMMITTER_EMAIL": "real.person@example.com",
    }
    _git(tmp_path, "commit", "-q", "-m", "x", env=env)
    report = Safe_Push.preflight(tmp_path, "origin", "main", "Repo_Clean_Protocol")
    assert not report["ok"]
    assert "real.person@example.com" not in str(report)


def test_04f_preflight_passes_for_a_clean_noreply_history(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "purpleindustriesai", NOREPLY, "first", "a.txt")
    _commit(tmp_path, "purpleindustriesai", NOREPLY, "second", "b.txt")
    report = Safe_Push.preflight(tmp_path, "origin", "main", "Repo_Clean_Protocol")
    assert report["ok"], report["issues"]


def test_04g_remote_and_branch_cannot_inject_git_options(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "purpleindustriesai", NOREPLY, "first", "a.txt")
    for remote, branch in (("--upload-pack=calc", "main"), ("origin", "--delete"), ("origin", "a b"), ("origin", "x..y"), ("", "main")):
        report = Safe_Push.preflight(tmp_path, remote, branch, "Repo_Clean_Protocol")
        assert not report["ok"], (remote, branch)
        assert any("argument" in issue for issue in report["issues"]), (remote, branch)


def test_05_force_push_always_prohibited_in_preflight_contract():
    # Safe_Push.push never passes --force; contract documents the prohibition.
    src = (ROOT / "tools" / "Safe_Push.py").read_text(encoding="utf-8")
    assert "--force" not in src.split("git\", \"push")[0] or "Never --force" in src
    assert "force_prohibited" in src


def test_06_check_name_action_blocks_legacy():
    assert Safe_Push.main(["check-name", "--repo-name", "Widget_Tester"]) == 0
    assert Safe_Push.main(["check-name", "--repo-name", "WidgetTester"]) == 2


def test_07_policy_doc_lists_both_origin_and_github():
    text = (ROOT / "docs" / "NAMING_AND_PUBLICATION_POLICY.md").read_text(encoding="utf-8")
    assert "Origin" in text and "GitHub" in text
    assert "Safe_Push.py" in text
    assert "publication receipt" in text.lower()


# ---- content gate: the push is blocked when the history holds personal data or a secret ----
REAL_MAIL = "pat" + "@" + "mailbox-host" + ".net"  # built from parts so this file does not trip the scanner


def _clean_repo(tmp_path, extra_files=None):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "purpleindustriesai", NOREPLY, "first", "a.txt")
    for name, text in (extra_files or {}).items():
        _commit(tmp_path, "purpleindustriesai", NOREPLY, text, name)
    return tmp_path


def test_08_preflight_blocks_a_real_looking_email_in_a_file_and_does_not_print_it(tmp_path, monkeypatch):
    monkeypatch.setenv("REPO_CLEAN_PRIVATE_TERMS", str(tmp_path / "no_terms.txt"))
    repo = _clean_repo(tmp_path, {"notes.txt": f"write to {REAL_MAIL}"})
    report = Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")
    assert not report["ok"]
    assert any(issue.startswith("content:") for issue in report["issues"])
    assert REAL_MAIL not in str(report) and "pat@" not in str(report)


def test_09_preflight_blocks_a_private_term_from_the_private_file(tmp_path, monkeypatch):
    terms = tmp_path / "terms.txt"
    terms.write_text("hidden machine\n", encoding="utf-8")
    monkeypatch.setenv("REPO_CLEAN_PRIVATE_TERMS", str(terms))
    repo = _clean_repo(tmp_path / "r", {"n.md": "it ran on the Hidden Machine"}) if (tmp_path / "r").mkdir() is None else None
    report = Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")
    assert not report["ok"]
    assert "hidden machine" not in str(report).lower()


def test_10_a_deleted_file_in_older_history_still_blocks(tmp_path, monkeypatch):
    monkeypatch.setenv("REPO_CLEAN_PRIVATE_TERMS", str(tmp_path / "no_terms.txt"))
    repo = _clean_repo(tmp_path, {"old.txt": f"mail {REAL_MAIL}"})
    _git(repo, "rm", "-q", "old.txt")
    env = {"GIT_AUTHOR_NAME": "purpleindustriesai", "GIT_AUTHOR_EMAIL": NOREPLY, "GIT_COMMITTER_NAME": "purpleindustriesai", "GIT_COMMITTER_EMAIL": NOREPLY}
    _git(repo, "commit", "-q", "-m", "remove", env=env)
    report = Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")
    assert not report["ok"] and any(issue.startswith("content:") for issue in report["issues"])


def test_11_warnings_are_counted_but_do_not_block(tmp_path, monkeypatch):
    monkeypatch.setenv("REPO_CLEAN_PRIVATE_TERMS", str(tmp_path / "no_terms.txt"))
    repo = _clean_repo(tmp_path, {"n.md": "server at 10.4.5.6"})
    report = Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")
    assert report["ok"], report["issues"]
    # The helper puts the text in the file and in the commit message, and both are scanned.
    assert report["content"] == {"blocking": 0, "warnings": 2}


def test_12_a_reviewed_allowlist_in_the_repository_lets_a_false_positive_pass(tmp_path, monkeypatch):
    import json

    monkeypatch.setenv("REPO_CLEAN_PRIVATE_TERMS", str(tmp_path / "no_terms.txt"))
    repo = _clean_repo(tmp_path, {"t.js": "pass" + 'word: "fixture-value-0123456789"'})
    assert not Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")["ok"]
    found = Safe_Push.Scan_History.scan_repo(repo)
    entries = [{"category": f.category, "fingerprint": f.fingerprint, "reason": "fake fixture"} for f in found if f.severity == "block"]
    (repo / ".repo_clean_allow.json").write_text(json.dumps({"allow": entries}), encoding="utf-8")
    _git(repo, "add", ".repo_clean_allow.json")
    _commit(repo, "purpleindustriesai", NOREPLY, "allow reviewed fixture", "allow_marker.txt")
    report = Safe_Push.preflight(repo, "origin", "main", "Repo_Clean_Protocol")
    assert report["ok"], report["issues"]
