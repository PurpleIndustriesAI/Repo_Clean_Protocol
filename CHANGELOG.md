# Change Log

All notable changes to this repository are listed here.

## 0.1.2 (2026-12-13)

- Private legacy-name mappings moved out of the repository. `Safe_Push.py` now
  reads the public self-example plus an optional private map file
  (`~/.repo_clean_protocol/rename_map.txt`, or the path named by
  `REPO_CLEAN_RENAME_MAP`, one `Old=New` per line). Publishing the map would
  publish the private names, the same rule as private terms.
- Genericize the naming policy table, the harness table, the install notes and
  the tests: no private project names, no references to private harnesses.
- Add the lessons of the 2026-12-13 mass scrub of the org's public repositories
  to SKILL.md §6 (pitfalls): set the machine identity to the noreply form before
  committing (`git var GIT_AUTHOR_IDENT`); identity-only dirt can be rewritten in
  place with a filter env-script and force push (old SHAs stay reachable until
  GitHub GCs, so real secrets still need full containment and a fresh history);
  per-path credential stores cause OAuth loops after renames (one stored
  credential with `credential.useHttpPath=false` and
  `credential.interactive=never`, diagnose with `git credential fill` and
  `GIT_TRACE_CREDENTIAL=1`); a stale second `gh` account breaks the helper chain
  (`gh auth status`, `gh auth logout -u`); agent runtimes inject `GIT_CONFIG_*`
  environment variables that break child git processes — scrub them in tests.
- Add machine-identity and credential-hygiene blocks to `docs/AuditChecklist.txt`
  and a short section to `README.md`.

## 0.1.1 (2026-12-13)

- Add `tools/Build_Release.py`: builds a release zip and its `.sha256` from a tag, and verifies that a zip equals a fresh build. The first release showed that plain `git archive` gave a different hash on a machine with `core.autocrlf` on, and that writing the zip to a pipe changes the headers. The tool turns the conversion off and writes to a file.
- Fix the release instructions in `SKILL.md`, the guide and the checklist to use the tool.

## 0.1.0 (2026-12-13)

First release.

- Add `tools/Scan_History.py`: a read only scan of every file, commit message and identity of every commit, or of a working tree. Findings are `block` or `warn`. It never prints a secret, the local part of an address or a private term. Private terms come from a file outside every repository. A reviewed false positive can be allowed by line fingerprint with a written reason; identities and private terms can never be allowed.
- Add a content gate to `tools/Safe_Push.py`. It scans every commit that a push would publish and blocks on a `block` finding.
- Add `tools/Harden_Repo.py`: checks, and with `--apply` sets, secret scanning, push protection, private vulnerability reporting, wiki, projects and Actions. It also checks forks and collaborators. It never changes visibility. Each change is a separate call, so a setting that the plan refuses does not stop the others. Secret scanning, push protection and private vulnerability reporting are enforced only on a public repository, because they are not available on a private one on a free plan.
- Add `templates/test_public_privacy.py`: a test for a public repository that has no private name in it.
- Fix `identity_ok`. It approved a commit when the author name matched, even with a real email address. It also approved any email that held the text "purpleindustries". It now approves only the numeric noreply address of an approved login.
- Check the author and the committer of every commit before a push. The gate checked only the author of the latest commit.
- Hide a non noreply address in the gate output and in the receipt.
- Reject a remote or a branch name that starts with a hyphen or holds unsafe characters. Pass `--` to `git push` and `git ls-remote`.
- Replace the naming rule of the protocol with the naming policy: words are separated, repository names use underscores. Archives are `Dirty_Repo_Archive_<Name>_<YYYYMMDD>`.
- Document the safeguards that were proven in the Core_Bot republish: private terms outside the repository, a reproducible release file built with `git archive`, a fresh anonymous clone check, local clone updates, and the fact that the protocol never needs the `delete_repo` scope.
- Replace a company address in a test with a reserved example address.
