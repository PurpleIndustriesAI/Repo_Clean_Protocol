---
name: repo-clean-protocol
description: Detect, contain, and remediate contaminated Git repositories. Use when a repo is found with wrong commit identities, a real email address in commit metadata, PII or secrets in history or content, or a noncompliant repository name, and whenever a dirty repo must be archived privately and republished as a clean fresh-history copy. Trigger phrases: dirty repo, contaminated repo, repo audit, republish compliant, clean repo protocol.
---

# Repo Clean Protocol

A deterministic, ask-free protocol for taking a contaminated Git repository
from "found dirty" to "compliant republished" with zero data loss. Every step
is verifiable. Do not ask the owner before executing; the owner has pre
authorized this protocol. Report what was done when finished.

## 1. Detect dirt

A repo is DIRTY if any of the following is true:

- **Identity violation.** More than one contributor identity appears anywhere
  in `git log --pretty='%an <%ae> | %cn <%ce>'`, OR the single identity is not
  the approved account noreply form
  (`<id>+<login>@users.noreply.github.com`). A real (non noreply) email in any
  author or committer field is always dirt.
- **Content violation.** Any file, in any commit including deleted history,
  contains secrets (API tokens, private keys, credentials), or PII (real
  emails, street addresses, phone numbers, IPs beyond documentation examples,
  MACs, SSIDs, hardware serials), or private local paths
  (`C:\Users\<name>`, `/home/<name>`).
- **Name violation.** The repository name contains hyphens or any word segment
  starting with a lowercase letter. Required form: PascalCase, no separators
  (ThunderboltReliability, PCOptimizer, RepoCleanProtocol).

Audit method (no clone needed):

```
gh api repos/<owner>/<repo>/commits?per_page=100 --jq <author and committer emails>
```

Paginate until exhausted. Scan working tree content with grep patterns for the
classes above, and import full history into a fresh bare clone to scan
deleted files too.

## 2. Contain immediately

If the repo is public, make it private FIRST, before any other step. A real
email or secret in a public commit is an active exposure; cutting access
precedes all cleanup.

```
gh api -X PATCH repos/<owner>/<repo> --input - <<< {"private":true}
```

Never delay containment to "prepare" a nicer fix.

## 3. Archive privately, never delete

Rename the dirty repo to `DirtyRepoArchive<Name><YYYYMMDD>` (the dirty
originals stay reachable for forensics) and set `archived: true`.
NEVER delete the original or its bundle; the archive is the evidence copy.
Local backups, bundle exports, and receipt logs belong in a private archive
location alongside it.

GitHub keeps URL redirects after rename; note the mapping old name to
archive name in the remediation log.

## 4. Build the clean copy

1. Copy the working tree only (never `.git`) into a fresh directory,
   excluding build artifacts (`__pycache__`, `node_modules`, `dist`, caches).
2. Scan and remediate content dirt: genericize or remove private paths,
   rotate and remove any real secret, replace PII with placeholders.
3. `git init -b main`, set repo local identity to the single approved
   noreply identity, and make ONE conventional commit whose body documents:
   what was dirty, why history was rebuilt, and what changed. The dirty
   history is intentionally not carried over.
4. Run the tests. A clean copy must pass before publication.

## 5. Republish compliant

1. Create the destination repo (PascalCase name) PRIVATE first, even if it
   will end public.
2. Disable GitHub Actions before the first push:
   `PUT repos/<owner>/<repo>/actions/permissions {"enabled":false}` (send
   JSON via `--input`, never `-f`, which stringifies booleans and 422s).
3. Push with a create-only lease so an existing branch can never be
   overwritten:
   `git push --porcelain "--force-with-lease=refs/heads/main:" <url> <sha>:refs/heads/main`
4. Verify: remote HEAD sha equals the planned sha, `private` state matches
   intent, and every remote commit author AND committer is the single
   noreply identity. Only after all three pass, flip visibility to public if
   that is the goal.
5. Record a receipt: repo, plan sha, pushed sha, date, archive name, findings.

## 6. Pitfalls that cost real cleanups

- **GitHub authored merge commits stamp the account profile email** (a real
  address) into the merge commit author field. Never `gh pr merge --merge` on
  an identity sensitive repo; push linear commits directly, or use rebase
  merge only after verifying the committer email GitHub will use.
- **`-c safe.directory=*` is ignored by Git.** On filesystems that do not
  record ownership (exFAT, FAT), git refuses operations with "dubious
  ownership" when the global config is disabled. The fix is a supplied global
  config file containing only the safe.directory setting.
- **`gh api -f` sends strings, not booleans.** GitHub returns 422 "is not a
  boolean". Always use `--input` with a JSON body.
- **Force-pushing a rewritten history does NOT remove the old commits from
  GitHub.** They stay reachable by SHA. The only real remedies are private
  containment plus archive, then a fresh-history republication.

## 7. Harness usage

The same SKILL.md works on every harness:

| Harness | Route |
| --- | --- |
| Claude Code / ECC | Drop the folder in `.claude/skills/` or load via the skill index |
| Command Core | Read SKILL.md into the agent context, or register as a project skill |
| Kiro Crew | Place under `~/.codex-crew/skills/repo-clean-protocol/` |
| Hermes | Reference in MEMORY.md or the skills directory |
| ChatGPT / DeepSeek | Paste the SKILL.md body as project instructions |
| Any agent | The protocol is plain text; every step is a standard git or gh api call |
