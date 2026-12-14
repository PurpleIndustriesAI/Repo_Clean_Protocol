"""Build_Release: a release zip that anyone can rebuild from the tag and compare by SHA 256."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("Build_Release", ROOT / "tools" / "Build_Release.py")
Build_Release = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(Build_Release)

IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "1+t@users.noreply.github.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "1+t@users.noreply.github.com"}


def git(cwd, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, **IDENTITY}
    return subprocess.run(["git", *args], cwd=cwd, env=env, text=True, capture_output=True, check=True).stdout


@pytest.fixture()
def repo(tmp_path):
    folder = tmp_path / "project"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    (folder / "a.txt").write_bytes(b"one\ntwo\n")
    (folder / "sub").mkdir()
    (folder / "sub" / "b.txt").write_bytes(b"three\n")
    (folder / ".gitignore").write_text("junk.txt\n", encoding="utf-8")
    (folder / "junk.txt").write_text("ignored", encoding="utf-8")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "first")
    git(folder, "tag", "-a", "v1.2.3", "-m", "release")
    return folder


def test_01_builds_a_prefixed_zip_and_a_checksum_file(repo, tmp_path):
    out = tmp_path / "out"
    zip_path, sum_path = Build_Release.build(repo, "v1.2.3", "My_Project", out)
    assert zip_path.name == "My_Project-1.2.3.zip" and sum_path.name == "My_Project-1.2.3.zip.sha256"
    names = zipfile.ZipFile(zip_path).namelist()
    assert "My_Project-1.2.3/a.txt" in names and "My_Project-1.2.3/sub/b.txt" in names
    assert not any("junk" in n or ".git/" in n for n in names)
    digest, star, name = sum_path.read_text(encoding="utf-8").strip().partition(" *")
    assert star and name == zip_path.name and len(digest) == 64


def test_02_the_same_tag_gives_the_same_bytes_whatever_the_line_ending_setting(repo, tmp_path):
    first, _ = Build_Release.build(repo, "v1.2.3", "My_Project", tmp_path / "one")
    git(repo, "config", "core.autocrlf", "true")
    second, _ = Build_Release.build(repo, "v1.2.3", "My_Project", tmp_path / "two")
    assert first.read_bytes() == second.read_bytes()
    assert b"\r\n" not in zipfile.ZipFile(second).read("My_Project-1.2.3/a.txt")


def test_03_verify_accepts_the_published_zip_and_rejects_a_changed_one(repo, tmp_path):
    zip_path, _ = Build_Release.build(repo, "v1.2.3", "My_Project", tmp_path / "out")
    assert Build_Release.verify(repo, "v1.2.3", "My_Project", zip_path)
    tampered = tmp_path / "tampered.zip"
    tampered.write_bytes(zip_path.read_bytes() + b"x")
    assert not Build_Release.verify(repo, "v1.2.3", "My_Project", tampered)


def test_04_bad_tags_and_names_are_refused(repo, tmp_path):
    for tag in ("1.2.3", "v1.2", "--output=x", "v1.2.3; calc", "v9.9.9"):
        with pytest.raises(Build_Release.BuildError):
            Build_Release.build(repo, tag, "My_Project", tmp_path / "bad")
    for name in ("", "--x", "a b", "../x"):
        with pytest.raises(Build_Release.BuildError):
            Build_Release.build(repo, "v1.2.3", name, tmp_path / "bad")


def test_05_cli_exit_codes(repo, tmp_path, capsys):
    out = tmp_path / "cli"
    assert Build_Release.main(["build", "--repo", str(repo), "--tag", "v1.2.3", "--name", "My_Project", "--out", str(out)]) == 0
    zip_path = out / "My_Project-1.2.3.zip"
    assert Build_Release.main(["verify", "--repo", str(repo), "--tag", "v1.2.3", "--name", "My_Project", "--zip", str(zip_path)]) == 0
    zip_path.write_bytes(b"not the release")
    assert Build_Release.main(["verify", "--repo", str(repo), "--tag", "v1.2.3", "--name", "My_Project", "--zip", str(zip_path)]) == 1
    assert Build_Release.main(["build", "--repo", str(repo), "--tag", "nope", "--name", "My_Project", "--out", str(out)]) == 2
