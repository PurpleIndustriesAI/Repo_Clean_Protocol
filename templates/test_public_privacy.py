"""Guard for a public repository: fails when personal data comes back into a text file.

Copy this file to the Tests folder of the repository. It needs only the Python standard library.
Private terms (names of your own machines, drives or people) are NOT kept here. They live in a
file outside every repository: ~/.repo_clean_protocol/private_terms.txt, or the file named by the
REPO_CLEAN_PRIVATE_TERMS variable. One literal per line, or `re:<regex>`. Without that file only
the generic checks run.
"""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
SKIP_NAMES = {"SHA256SUMS.txt"}
TEXT_SUFFIXES = {".py", ".md", ".html", ".json", ".ps1", ".cmd", ".mjs", ".js", ".ts", ".txt", ".patch", ".yaml", ".yml", ".toml", ".cfg"}

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"users\.noreply\.github\.com|noreply|@example\.(?:com|org|net)|\.example$|\.invalid$|\.test$|@\d|@types/|@latest|@next", re.IGNORECASE)
USER_PATH = re.compile(
    r"[A-Za-z]:[\\/]+Users[\\/]+(?!<|%|\$|\{|Public\b|Default\b|USERNAME|YOU\b|you\b|user\b|User\b|owner\b|name\b|example\b|me\b)[^\\/\s\"'`<>|*?]+"
    r"|(?:/Users|/home)/(?!<|\$|\{|user\b|you\b|USER|name\b|owner\b|runner\b|node\b|app\b|example\b)[A-Za-z0-9._-]+")
SECRET = re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def private_terms():
    path = Path(os.environ.get("REPO_CLEAN_PRIVATE_TERMS") or Path.home() / ".repo_clean_protocol" / "private_terms.txt")
    if not path.is_file():
        return []
    lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.strip().startswith("#")]
    return [re.compile(l[3:] if l.startswith("re:") else re.escape(l), re.IGNORECASE) for l in lines]


def lines():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(base) / name
            if name in SKIP_NAMES or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                yield f"{path.relative_to(ROOT).as_posix()}:{number}", line


class PublicPrivacyTests(unittest.TestCase):
    def check(self, label, find):
        found = [f"{where}: {label}" for where, line in lines() if find(line)]
        self.assertEqual(found, [], "Replace each with a generic word, a placeholder or an example.com address")

    def test_no_real_looking_email_addresses(self):
        self.check("email address", lambda line: any(not EMAIL_OK.search(m) for m in EMAIL.findall(line)))

    def test_no_personal_user_paths(self):
        self.check("personal path", lambda line: bool(USER_PATH.search(line)))

    def test_no_secret_shapes(self):
        self.check("secret", lambda line: bool(SECRET.search(line)))

    def test_no_private_terms_from_the_private_file(self):
        terms = private_terms()
        self.check("private term", lambda line: any(t.search(line) for t in terms))


if __name__ == "__main__":
    unittest.main()
