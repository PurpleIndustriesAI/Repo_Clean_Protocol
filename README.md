# Repo Clean Protocol

A deterministic, ask-free protocol for detecting, containing, and remediating
contaminated Git repositories, then republishing a clean, fresh-history copy
under a compliant name and a single contributor identity.

**Open [docs/index.html](docs/index.html) for the offline human guide.**

## What it does

1. **Detects dirt**: wrong commit identities, real (non noreply) emails in
   author or committer metadata, secrets and PII anywhere in history
   including deleted files and commit messages, details of your own machines
   (device models, host names, drive labels, local paths), and repository
   names that do not separate their words.
2. **Contains**: makes an exposed repo private immediately, before anything
   else.
3. **Archives**: renames the dirty repo to
   `Dirty_Repo_Archive_<Name>_<YYYYMMDD>` and archives it. Originals are never
   deleted, so the protocol never needs the `delete_repo` scope.
4. **Rebuilds**: fresh history from the sanitized working tree, one
   conventional commit documenting why, tested before publication.
5. **Republishes**: private first, Actions disabled before the first push,
   a content gate on every commit that the push would publish, create-only
   branch lease, full remote verification (sha, identity, visibility, a fresh
   anonymous clone), GitHub hardening, a reproducible release asset and a dated
   receipt.

## Files

| File | Purpose |
| --- | --- |
| `SKILL.md` | The agent skill (drop into any harness skill folder) |
| `docs/index.html` | Offline HTML guide for humans |
| `docs/AuditChecklist.txt` | The exact commands, in order |
| `tools/Safe_Push.py` | Publication gate: name, identity of every commit, content gate, remote sha, receipt |
| `tools/Scan_History.py` | Read only scan of every file, commit message and identity (or a working tree) |
| `tools/Harden_Repo.py` | Check or apply the GitHub settings of a public repository |
| `tools/Build_Release.py` | Build a release zip and its checksum from a tag, and verify that a zip can be rebuilt byte for byte |
| `templates/test_public_privacy.py` | Test to copy into a public repository so personal data cannot return |

## Install as a skill

Copy the `SKILL.md` folder into the skill directory your harness reads
(`.claude/skills/`, your agent host's skills directory, or paste the
body into project instructions). See the table at the end of `SKILL.md` for
per harness routes.

## Machine identity and credential hygiene

Set the machine's global git identity to the GitHub noreply form
(`git var GIT_AUTHOR_IDENT` must show it) before committing a clean copy.
Keep credentials healthy: one stored github.com credential
(`credential.useHttpPath=false`, `credential.interactive=never`), log stale
second accounts out of `gh`, and repoint local clone remotes after renames.
See SKILL.md §6 for the full pitfalls list, and keep legacy-name mappings in
the private `~/.repo_clean_protocol/rename_map.txt` file, never in the repo.

## Why not just force-push the history away?

Force-pushing a rewritten history does NOT remove the old commits from
GitHub; they stay reachable by SHA indefinitely. The reliable remedies are
private containment, a preserved archive, and a fresh-history republication,
which is exactly what this protocol does.

## Private terms stay private

Names of your own machines, drives and people must never be written into a
public repository, not even in a test that guards against them. Put them in
`~/.repo_clean_protocol/private_terms.txt` (one literal per line, or
`re:<regex>`), outside every repository. `Scan_History.py`, `Safe_Push.py` and
the test template read that file and never print what matched.

## Run the tools

```
python tools/Scan_History.py <repo or mirror>            # whole history
python tools/Scan_History.py <dir> --worktree            # files on disk
python tools/Safe_Push.py preflight --repo-name <Name>   # identity and content gate
python tools/Harden_Repo.py <owner>/<repo> --expect-visibility public          # check
python tools/Harden_Repo.py <owner>/<repo> --expect-visibility public --apply  # fix
# Secret scanning, push protection and private vulnerability reporting need a public
# repository: on a private one they show as skip, so run the tool again after publication.
python tools/Build_Release.py build --repo <dir> --tag v<ver> --name <Name> --out <dir>
python tools/Build_Release.py verify --repo <dir> --tag v<ver> --name <Name> --zip <file>
python -m pytest tests                                   # the tools' own tests
```

## Known limitations

- Content scanning is pattern based; it catches the common secret, email,
  path, and identifier classes but is not a substitute for a full secret
  scanner. A reviewed false positive can be allowed by line fingerprint in
  `.repo_clean_allow.json`, with a written reason.
- The protocol assumes you control the destination account and that the
  approved identity is a GitHub noreply address.

## Safe_Push publication gate

See `docs/NAMING_AND_PUBLICATION_POLICY.md` and `tools/Safe_Push.py` for Capitalized_Underscore naming and Origin+GitHub publication checks.

`Safe_Push.py` approves only one identity form: the numeric noreply address
`<id>+<login>@users.noreply.github.com` of an approved login, with an
approved name. A matching name alone never approves a commit. An address on
a company domain does not pass, because it can be a real mailbox. The gate
checks the author and the committer of every commit that a push would
publish, not only the latest commit. It hides any other address in its
output and in its receipt. It also rejects a remote or a branch name that
git could read as an option.
