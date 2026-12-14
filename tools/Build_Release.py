#!/usr/bin/env python3
"""Build a release zip that anyone can rebuild from the tag and compare by SHA 256.

`git archive` converts line endings with the local `core.autocrlf` setting, so the same tag can give
different bytes on two machines. This tool turns that setting off for the build, writes the zip to
a file (a pipe changes the zip headers) and writes `<zip>.sha256` next to it.

  python Build_Release.py build  --repo <dir> --tag v1.2.3 --name <Name> --out <dir>
  python Build_Release.py verify --repo <dir> --tag v1.2.3 --name <Name> --zip <file>

Exit code: 0 ok, 1 the zip does not match the tag, 2 bad usage or git failure.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TAG_RE = re.compile(r"v(\d+\.\d+\.\d+)")
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._]*")


class BuildError(RuntimeError):
    pass


def _check(tag: str, name: str) -> str:
    match = TAG_RE.fullmatch(tag or "")
    if not match:
        raise BuildError("the tag must look like v1.2.3")
    if not NAME_RE.fullmatch(name or "") or ".." in name:
        raise BuildError("the name may hold letters, digits, dots and underscores only")
    return match.group(1)


def _archive(repo: Path, tag: str, name: str, version: str, target: Path) -> None:
    command = ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=zip", "-6",
               f"--prefix={name}-{version}/", "-o", str(target), f"refs/tags/{tag}"]
    done = subprocess.run(command, cwd=repo, text=True, capture_output=True, timeout=120)
    if done.returncode != 0:
        raise BuildError(f"git archive failed: {(done.stderr or '').strip()[:200]}")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(repo: Path, tag: str, name: str, out: Path) -> tuple[Path, Path]:
    version = _check(tag, name)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / f"{name}-{version}.zip"
    _archive(Path(repo), tag, name, version, zip_path)
    sum_path = out / f"{zip_path.name}.sha256"
    sum_path.write_text(f"{sha256_of(zip_path)} *{zip_path.name}\n", encoding="utf-8", newline="\n")
    return zip_path, sum_path


def verify(repo: Path, tag: str, name: str, zip_path: Path) -> bool:
    """True when the zip equals a fresh build from the tag, byte for byte."""
    with tempfile.TemporaryDirectory() as folder:
        rebuilt, _ = build(repo, tag, name, Path(folder))
        return sha256_of(rebuilt) == sha256_of(Path(zip_path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify a reproducible release zip")
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("--repo", default=".")
    parser.add_argument("--tag", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--out", help="folder for the zip and its .sha256 (build)")
    parser.add_argument("--zip", help="the zip to compare (verify)")
    args = parser.parse_args(argv)
    try:
        if args.action == "build":
            if not args.out:
                raise BuildError("--out is required for build")
            zip_path, sum_path = build(Path(args.repo), args.tag, args.name, Path(args.out))
            print(f"{sha256_of(zip_path)} *{zip_path.name}\nwrote {zip_path}\nwrote {sum_path}")
            return 0
        if not args.zip:
            raise BuildError("--zip is required for verify")
        same = verify(Path(args.repo), args.tag, args.name, Path(args.zip))
        print("match" if same else "MISMATCH: the zip is not what this tag builds")
        return 0 if same else 1
    except BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
