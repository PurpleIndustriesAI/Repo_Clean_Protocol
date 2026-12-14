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
- **Content violation.** Any file, any commit message or any deleted file in
  history contains secrets (API tokens, private keys, credentials), or PII (real
  emails, street addresses, phone numbers, IPs beyond documentation examples,
  MACs, SSIDs, hardware serials), or private local paths
  (`C:\Users\<name>`, `/home/<name>`, data folders on a named drive), or
  security relevant details of your own machines: a device make or model, a host
  name, a drive label. Replace them with generic words
  or placeholders such as `<DATA_ROOT>`.
- **Name violation.** A repository name must separate its words: capitalized
  words joined by underscores, because GitHub allows no spaces
  (`Repo_Clean_Protocol`, `Resume_Lab`, `Expedient_Employment`). Titles,
  descriptions and folder names use spaces first. Check a name with
  `python tools/Safe_Push.py check-name --repo-name <Name>`.

Audit method:

```
git clone --mirror https://github.com/<owner>/<repo>.git scan.git
python tools/Scan_History.py scan.git
```

`Scan_History.py` is read only. It scans every file of every commit (deleted
files too), every commit message and every author and committer identity. A
`block` finding is a real looking email, a secret, a personal user path, a
commit identity that is not a noreply address, or a private term from your own
list. A `warn` finding is an address like number, a drive path, a hardware make
or model, a host name or a high entropy string: read each one. The output never
prints a secret, the local part of an address or a private term.

Keep your private terms (names of your machines, drives and people) in
`~/.repo_clean_protocol/private_terms.txt`, OUTSIDE every repository. One
literal per line, or `re:<regex>`. Never write a private term into a test, a
document, a commit message or a change log of a public repository: that
publishes it. A false positive that you have read and judged harmless goes in
`.repo_clean_allow.json` with a reason (`--suggest-allow` prints the entries).
An identity or a private term can never be allowed.

## 2. Contain immediately

If the repo is public, make it private FIRST, before any other step. A real
email or secret in a public commit is an active exposure; cutting access
precedes all cleanup.

```
gh api -X PATCH repos/<owner>/<repo> --input - <<< {"private":true}
```

Never delay containment to "prepare" a nicer fix.

## 3. Archive privately, never delete

Rename the dirty repo to `Dirty_Repo_Archive_<Name>_<YYYYMMDD>` (the dirty
originals stay reachable for forensics) and set `archived: true`. Keep it
private. NEVER delete the original or its bundle; the archive is the evidence
copy. This works without the `delete_repo` scope, and the protocol never needs
that scope.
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
4. Run `python tools/Scan_History.py <dir> --worktree` on the copy and fix every
   `block` finding. Review each `warn` finding. Copy `templates/test_public_privacy.py`
   to the project's Tests folder so that personal data cannot come back.
5. Run the tests. A clean copy must pass before publication. If the project
   has a checksum manifest, rebuild it after every edit, and run the project's
   own verifier.

## 5. Republish compliant

1. Create the destination repo (compliant name, section 1) PRIVATE first, even
   if it will end public. Making it public needs the owner's approval.
2. Disable GitHub Actions before the first push:
   `PUT repos/<owner>/<repo>/actions/permissions {"enabled":false}` (send
   JSON via `--input`, never `-f`, which stringifies booleans and 422s).
3. Push with a create-only lease so an existing branch can never be
   overwritten:
   `git push --porcelain "--force-with-lease=refs/heads/main:" <url> <sha>:refs/heads/main`
   Run `python tools/Safe_Push.py preflight --repo-name <Name>` before the push.
   It blocks on a wrong identity in ANY commit and on any `block` finding in
   the history that the push would publish. `push` runs the same gate.
4. Verify: remote HEAD sha equals the planned sha, `private` state matches
   intent, and every remote commit author AND committer is the single
   noreply identity. Make a fresh anonymous clone (no credentials) and run the
   project's tests and `Scan_History.py` on it. Only after all of that passes,
   flip visibility to public if that is the goal.
5. Apply and check the repository settings:
   `python tools/Harden_Repo.py <owner>/<repo> --apply --expect-visibility <public|private>`.
   It turns off wiki, projects and Actions, and checks that there are no forks
   and that the owner is the only collaborator. Secret scanning, push
   protection and private vulnerability reporting are free only on a public
   repository, so on a private one the tool reports them as `skip`. Run the
   tool again right after the repository becomes public: it then turns them
   on and enforces them.
6. Publish the release. Tag the commit, then build the
   asset from the tag with `python tools/Build_Release.py build --repo <dir>
   --tag v<version> --name <Name> --out <dir>`. It writes `<Name>-<version>.zip`
   and `<Name>-<version>.zip.sha256`. Anyone can then run `Build_Release.py verify`
   on a fresh clone and get the same bytes. Plain `git archive` is not enough:
   it follows the local `core.autocrlf` setting and, when written to a pipe,
   changes the zip headers, so two machines get different hashes for one tag.
7. Update the local clones: point each remote at the right repository (the
   archive keeps the old history, the new repository has an unrelated one) and
   record the change in the rename log.
8. Record a receipt: repo, plan sha, pushed sha, date, archive name, findings.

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
- **A guard that lists your private terms publishes them.** A test that fails on
  the name of your laptop contains the name of your laptop. Keep the terms in
  the private file outside the repository. A regex that splits the word
  (`Lap[t]op`) hides nothing.
- **A release asset keeps the old content.** A zip built before the clean up is
  still downloadable from the old release. Rebuild the asset from the clean tag
  and publish a new release. Build it with `tools/Build_Release.py` so it can be reproduced.
- **The same tag gave a different zip on another machine.** `git archive` converts
  line endings with `core.autocrlf` (Git for Windows sets it to true) and
  writes different headers to a pipe than to a file. Use `Build_Release.py`, which
  turns the conversion off and writes to a file.
- **A scan is noisy on purpose.** Fake test values, example addresses and
  third party text in lock files will show up. Read each finding, then allow the
  harmless ones by line fingerprint with a written reason. Never lower a pattern.
- **A new repository with the old name** breaks the redirect of the renamed one.
  That is wanted here: the archive must not answer to the public name. Update
  every local clone that still points at the old repository.
- **No `delete_repo` scope** is normal and safe. The protocol renames and archives
  instead of deleting, so it never needs the scope.
- **Machine identity must be the noreply form before you commit.** Set the global
  `user.name`/`user.email` to the GitHub noreply identity and verify with
  `git var GIT_AUTHOR_IDENT` before the first commit of a clean copy. Any other
  identity in even one commit is dirt.
- **Identity-only dirt can be rewritten in place.** When the only problem is the
  author/committer email (no real secrets or PII), rewrite with a filter
  env-script and force push: `git filter-branch --env-filter ...` or
  `git filter-repo --email-callback`, then `git push --force`. The old SHAs stay
  reachable until GitHub garbage-collects them, so this is acceptable for
  identity-only dirt but NEVER sufficient for real secrets — those need the full
  contain, archive and rebuild flow of sections 2-4.
- **Credential stores that key on the URL path cause OAuth loops after renames.**
  After renaming a repository, every stored credential keyed to the old URL path
  is stale. Set `credential.useHttpPath=false`, keep ONE stored github.com
  credential (`gh auth token | git credential approve` with `protocol=https` and
  `host=github.com`), and set `credential.interactive=never` so git fails fast
  instead of popping a dialog on every command. Diagnose with
  `git credential fill` and `GIT_TRACE_CREDENTIAL=1 git ls-remote`.
- **A stale second account breaks the credential helper chain.** If a machine was
  ever signed into another GitHub account, `gh` may resolve the wrong one. Check
  `gh auth status`, log the stale account out (`gh auth logout -u <name>`), and
  re-check that `gh auth token` returns the intended account's token.
- **Agent runtimes inject `GIT_CONFIG_*` environment variables** that leak into
  child git processes and break tests that count on a clean config. When a test
  spawns git, scrub `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` and
  `GIT_CONFIG_VALUE_*` from the child environment (or set
  `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` to a known file).

## 7. Tools

| Tool | What it does | Exit code |
| --- | --- | --- |
| `tools/Safe_Push.py` | `check-name`, `preflight` and `push`: name, destination, identity of every commit, content gate, remote sha, receipt. Never forces. | 0 ok, 1 push failed, 2 blocked |
| `tools/Scan_History.py` | Read only scan of every file, message and identity, or of a working tree (`--worktree`). | 0 ok, 1 findings at or above `--fail-on`, 2 usage |
| `tools/Harden_Repo.py` | Checks GitHub settings, changes them only with `--apply`. | 0 all pass, 1 a check fails, 2 usage |
| `tools/Build_Release.py` | `build` a release zip and its `.sha256` from a tag, `verify` that a zip equals a fresh build. | 0 ok, 1 mismatch, 2 usage |
| `templates/test_public_privacy.py` | Test to copy into a public repository. | pass or fail |

## 8. Harness usage

The same SKILL.md works on every harness:

| Harness | Route |
| --- | --- |
| Claude Code / ECC | Drop the folder in `.claude/skills/` or load via the skill index |
| ChatGPT / DeepSeek | Paste the SKILL.md body as project instructions |
| Codex / other CLI agents | Place under your agent host's skills directory (for example `~/.codex/skills/repo-clean-protocol/`) |
| Any agent | The protocol is plain text; every step is a standard git or gh api call |
