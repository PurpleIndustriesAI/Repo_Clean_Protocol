"""templates/test_public_privacy.py, copied into a throwaway project and run for real."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_MAIL = "pat" + "@" + "mailbox-host" + ".net"
USER_PATH = "C:" + "\\Users\\" + "jsmith" + "\\Desktop"
GH_TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"


def project(tmp_path: Path, files: dict[str, str]) -> Path:
    (tmp_path / "Tests").mkdir()
    shutil.copy(ROOT / "templates" / "test_public_privacy.py", tmp_path / "Tests" / "test_public_privacy.py")
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def run_guard(folder: Path, terms: Path | None = None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "REPO_CLEAN_PRIVATE_TERMS"}
    env["REPO_CLEAN_PRIVATE_TERMS"] = str(terms or folder / "no_terms.txt")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "Tests"], cwd=folder, env=env, text=True, capture_output=True, timeout=120)


def test_01_a_clean_project_passes(tmp_path):
    done = run_guard(project(tmp_path, {"README.md": "Write to ops@example.com. Home is C:\\Users\\<NAME>\\App.\n"}))
    assert done.returncode == 0, done.stderr


def test_02_each_generic_check_fails_on_its_own_kind_of_data(tmp_path):
    for text in (f"mail {REAL_MAIL}\n", f"see {USER_PATH}\n", f"token {GH_TOKEN}\n"):
        folder = tmp_path / str(abs(hash(text)))
        folder.mkdir()
        done = run_guard(project(folder, {"notes.md": text}))
        assert done.returncode != 0, text


def test_03_private_terms_come_only_from_the_outside_file(tmp_path):
    terms = tmp_path / "terms.txt"
    terms.write_text("hidden machine\n", encoding="utf-8")
    folder = tmp_path / "p"
    folder.mkdir()
    proj = project(folder, {"n.md": "built on the Hidden Machine\n"})
    assert run_guard(proj, terms).returncode != 0
    assert run_guard(proj).returncode == 0, "without the private file only the generic checks run"
    assert "hidden machine" not in (proj / "Tests" / "test_public_privacy.py").read_text(encoding="utf-8").lower()
