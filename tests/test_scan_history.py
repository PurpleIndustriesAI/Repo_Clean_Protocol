"""Scan_History: a read only scan of every file, every commit message and every identity of a repository."""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("Scan_History", ROOT / "tools" / "Scan_History.py")
Scan_History = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(Scan_History)

NOREPLY = "329276754+purpleindustriesai@users.noreply.github.com"
# Fixtures are assembled from parts, so this test file does not trip the scanner it tests.
REAL_MAIL = "pat" + "@" + "mailbox-host" + ".net"
GMAIL = "pat" + "@" + "gmail" + ".com"
GH_TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
AWS_KEY = "AK" + "IA" + "ABCDEFGHIJKLMNOP"
PEM = "-----BEGIN " + "RSA PRIVATE KEY-----"
USER_PATH = "C:" + "\\Users\\" + "jsmith" + "\\Documents"


def git(repo: Path, *args: str, env_email: str = NOREPLY) -> str:
    env = {"GIT_AUTHOR_NAME": "PurpleIndustriesAI", "GIT_AUTHOR_EMAIL": env_email,
           "GIT_COMMITTER_NAME": "PurpleIndustriesAI", "GIT_COMMITTER_EMAIL": env_email,
           "PATH": __import__("os").environ["PATH"], "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", ""),
           "HOME": str(repo), "USERPROFILE": str(repo)}
    done = subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], text=True, capture_output=True, env=env)
    assert done.returncode == 0, done.stderr
    return done.stdout


def make_repo(tmp_path: Path, files: dict[str, str], message: str = "Add files", email: str = NOREPLY) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message, env_email=email)
    return repo


def categories(findings, severity=None):
    return sorted({f.category for f in findings if severity is None or f.severity == severity})


def test_01_a_clean_repository_has_no_findings(tmp_path):
    repo = make_repo(tmp_path, {"README.md": "Contact: ops@example.com\nSee C:\\Users\\<NAME>\\Project\nHome: %USERPROFILE%\n"})
    assert Scan_History.scan_repo(repo) == []


def test_02_real_looking_email_secret_key_and_user_path_block(tmp_path):
    text = f"mail {REAL_MAIL}\ntoken {GH_TOKEN}\naws {AWS_KEY}\n{PEM}\npath {USER_PATH}\n"
    repo = make_repo(tmp_path, {"notes.txt": text})
    found = Scan_History.scan_repo(repo)
    assert {"email", "secret_token", "windows_user_path"} <= set(categories(found, "block"))


def test_03_a_deleted_file_in_an_older_commit_is_still_found(tmp_path):
    repo = make_repo(tmp_path, {"old.txt": f"mail {GMAIL}\n"})
    git(repo, "rm", "-q", "old.txt")
    git(repo, "commit", "-q", "-m", "Remove the file")
    assert not (repo / "old.txt").exists()
    assert "email" in categories(Scan_History.scan_repo(repo), "block")


def test_04_a_commit_message_with_an_address_is_found(tmp_path):
    repo = make_repo(tmp_path, {"a.txt": "ok\n"}, message=f"Fix a thing\n\nCo-authored-by: Pat <{REAL_MAIL}>")
    found = Scan_History.scan_repo(repo)
    assert any(f.category == "email" and f.path.startswith("commit message@") for f in found)


def test_05_a_commit_identity_that_is_not_noreply_blocks_and_is_hidden(tmp_path):
    repo = make_repo(tmp_path, {"a.txt": "ok\n"}, email=REAL_MAIL)
    found = Scan_History.scan_repo(repo)
    ident = [f for f in found if f.category == "commit_identity"]
    assert ident and all(f.severity == "block" for f in ident)
    assert all(REAL_MAIL not in f.evidence for f in found), "a real address must never be printed"


def test_06_evidence_never_holds_the_secret_or_the_address(tmp_path):
    repo = make_repo(tmp_path, {"n.txt": f"{REAL_MAIL}\n{GH_TOKEN}\n"})
    shown = json.dumps([f._asdict() for f in Scan_History.scan_repo(repo)])
    assert REAL_MAIL not in shown and GH_TOKEN not in shown and "mailbox-host" in shown  # the domain may show, the person may not


def test_07_private_terms_from_a_file_outside_the_repository_block_without_being_printed(tmp_path):
    terms = tmp_path / "private_terms.txt"
    terms.write_text("# one literal per line\nsecretlaptop 9000\nre:Drive[0-9]{3}\n", encoding="utf-8")
    repo = make_repo(tmp_path, {"n.md": "Tested on a SecretLaptop 9000 and Drive123.\n"})
    found = Scan_History.scan_repo(repo, terms=Scan_History.load_private_terms(terms))
    hits = [f for f in found if f.category == "private_term"]
    assert len(hits) == 2 and all(f.severity == "block" for f in hits)
    assert "secretlaptop" not in json.dumps([f._asdict() for f in found]).lower()


def test_08_warnings_do_not_block(tmp_path):
    repo = make_repo(tmp_path, {"n.md": "Drive D:\\Projects\\App\\run.cmd and host 10.4.5.6 and RTX 4090\n"})
    found = Scan_History.scan_repo(repo)
    assert found and categories(found, "block") == []
    assert {"drive_path", "ipv4", "hardware_make_model"} <= set(categories(found, "warn"))


def test_09_documentation_values_are_not_findings(tmp_path):
    text = ("a@example.com b@example.org <EMAIL> 127.0.0.1 0.0.0.0 C:\\Users\\Public\\x %APPDATA% pkg@1.2.3 @types/node token: <token> "
            "192.0.2.7 198.51.100.1 203.0.113.9 Path.home() Path.home()/'.cache'\n")
    assert Scan_History.scan_repo(make_repo(tmp_path, {"d.md": text})) == []


def test_10_the_working_tree_scan_sees_uncommitted_files_and_skips_git(tmp_path):
    repo = make_repo(tmp_path, {"a.txt": "ok\n"})
    (repo / "new.txt").write_text(f"{REAL_MAIL}\n", encoding="utf-8")
    found = Scan_History.scan_tree(repo)
    assert [f.path for f in found] == ["new.txt"] and found[0].severity == "block"


def test_11_cli_exit_codes_and_the_fail_on_switch(tmp_path, capsys):
    blocked = make_repo(tmp_path, {"n.txt": f"{REAL_MAIL}\n"})
    assert Scan_History.main([str(blocked)]) == 1
    assert Scan_History.main([str(blocked), "--fail-on", "never"]) == 0
    warn_dir = tmp_path / "w"
    warn_dir.mkdir()
    warned = make_repo(warn_dir, {"n.md": "host 10.4.5.6\n"})
    assert Scan_History.main([str(warned)]) == 0
    assert Scan_History.main([str(warned), "--fail-on", "warn"]) == 1
    assert Scan_History.main([str(tmp_path / "missing")]) == 2


def test_12_the_default_terms_file_is_outside_every_repository():
    default = Scan_History.default_terms_path()
    assert ".repo_clean_protocol" in str(default) and "private_terms" in default.name


def test_13_a_reviewed_allowlist_entry_suppresses_one_line_of_one_category(tmp_path):
    line = "pass" + 'word: "fixture-value-0123456789"\n'
    repo = make_repo(tmp_path, {"t.js": line + f"mail {REAL_MAIL}\n"})
    found = Scan_History.scan_repo(repo)
    token = next(f for f in found if f.category == "secret_token")
    allow = tmp_path / "allow.json"
    allow.write_text(json.dumps({"allow": [{"category": "secret_token", "fingerprint": token.fingerprint, "reason": "fake fixture value"}]}), encoding="utf-8")
    kept = Scan_History.apply_allowlist(found, Scan_History.load_allowlist(allow))
    assert "secret_token" not in categories(kept) and "email" in categories(kept)


def test_14_an_allowlist_entry_without_a_reason_is_refused(tmp_path):
    allow = tmp_path / "allow.json"
    allow.write_text(json.dumps({"allow": [{"category": "email", "fingerprint": "0" * 16, "reason": ""}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        Scan_History.load_allowlist(allow)
    allow.write_text("not json", encoding="utf-8")
    with pytest.raises(ValueError):
        Scan_History.load_allowlist(allow)


def test_15_identities_and_private_terms_can_never_be_allowlisted(tmp_path):
    terms = tmp_path / "terms.txt"
    terms.write_text("hidden machine\n", encoding="utf-8")
    repo = make_repo(tmp_path, {"n.md": "the hidden machine\n"}, email=REAL_MAIL)
    found = Scan_History.scan_repo(repo, terms=Scan_History.load_private_terms(terms))
    entries = {(f.category, f.fingerprint) for f in found}
    kept = Scan_History.apply_allowlist(found, entries)
    assert {"private_term", "commit_identity"} <= set(categories(kept))


def test_16_the_cli_reads_the_allowlist_from_the_worktree_and_can_suggest_entries(tmp_path, capsys):
    repo = make_repo(tmp_path, {"t.js": "pass" + 'word: "fixture-value-0123456789"\n'})
    assert Scan_History.main([str(repo)]) == 1
    capsys.readouterr()
    assert Scan_History.main([str(repo), "--suggest-allow"]) == 0
    suggestion = json.loads(capsys.readouterr().out)
    assert suggestion["allow"] and all(e["reason"] == "" for e in suggestion["allow"])
    (repo / ".repo_clean_allow.json").write_text(json.dumps({"allow": [
        {"category": f.category, "fingerprint": f.fingerprint, "reason": "fake fixture"} for f in Scan_History.scan_repo(repo) if f.category == "secret_token"]}), encoding="utf-8")
    assert Scan_History.main([str(repo), "--worktree"]) == 0
