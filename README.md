# RepoCleanProtocol

A deterministic, ask-free protocol for detecting, containing, and remediating
contaminated Git repositories, then republishing a clean, fresh-history copy
under a compliant name and a single contributor identity.

**Open [docs/index.html](docs/index.html) for the offline human guide.**

## What it does

1. **Detects dirt**: wrong commit identities, real (non noreply) emails in
   author or committer metadata, secrets and PII anywhere in history
   including deleted files, and noncompliant repository names (hyphens or
   lowercase word segments).
2. **Contains**: makes an exposed repo private immediately, before anything
   else.
3. **Archives**: renames the dirty repo to
   `DirtyRepoArchive<Name><YYYYMMDD>` and archives it. Originals are never
   deleted.
4. **Rebuilds**: fresh history from the sanitized working tree, one
   conventional commit documenting why, tested before publication.
5. **Republishes**: private first, Actions disabled before the first push,
   create-only branch lease, full remote verification (sha, identity,
   visibility), and a dated receipt.

## Files

| File | Purpose |
| --- | --- |
| `SKILL.md` | The agent skill (drop into any harness skill folder) |
| `docs/index.html` | Offline HTML guide for humans |
| `docs/AuditChecklist.txt` | The exact commands, in order |

## Install as a skill

Copy the `SKILL.md` folder into the skill directory your harness reads
(`.claude/skills/`, `~/.codex-crew/skills/repo-clean-protocol/`, or paste the
body into project instructions). See the table at the end of `SKILL.md` for
per harness routes.

## Why not just force-push the history away?

Force-pushing a rewritten history does NOT remove the old commits from
GitHub; they stay reachable by SHA indefinitely. The reliable remedies are
private containment, a preserved archive, and a fresh-history republication,
which is exactly what this protocol does.

## Known limitations

- Content scanning is pattern based; it catches the common secret, email,
  path, and identifier classes but is not a substitute for a full secret
  scanner.
- The protocol assumes you control the destination account and that the
  approved identity is a GitHub noreply address.

## Safe_Push publication gate

See `docs/NAMING_AND_PUBLICATION_POLICY.md` and `tools/Safe_Push.py` for Capitalized_Underscore naming and Origin+GitHub publication checks.
