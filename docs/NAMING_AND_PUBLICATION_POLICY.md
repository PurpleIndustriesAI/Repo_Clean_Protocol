# Purple Industries Naming and Publication Policy

Effective 2026-12-06. Applies to **Origin** and **GitHub** repositories.

## Repository naming

Capitalized words separated by underscores for both Origin and GitHub:

| Previous | Required |
| --- | --- |
| RepoCleanProtocol | Repo_Clean_Protocol |
| AnyCamelCaseName | Any_Camel_Case_Name |
| Any-Hyphenated-Name | Any_Hyphenated_Name |

Legacy mappings for private names live in the private
`~/.repo_clean_protocol/rename_map.txt` file (one `Old=New` per line), never in
a public repository.

User-facing product names keep spaces (for example `Repo Clean Protocol`).

## Retired repositories

Keep private. Prefer prefixes:

- `Archive_<Name>_<YYYYMMDD>`
- `Dirty_Repo_Archive_<Name><YYYYMMDD>` (legacy containment archives)

Preserve history and recovery assets. Do not delete unless explicitly requested.

## Publication protocol (Origin and GitHub)

Both destinations require, in order:

1. Naming compliance
2. Privacy verification
3. Credential / history audit (`tools/Scan_History.py`: blocks on a real looking email, a secret, a personal path, a non noreply identity or a private term)
4. Commit identity verification (`purpleindustriesai`, author and committer of every commit)
5. Local testing
6. Remote SHA verification after push
7. Archive preservation when replacing a dirty history
8. GitHub settings for a public repository (`tools/Harden_Repo.py`)

Unauthorized force pushes are prohibited. A publication receipt is required after every successful push.

Use `tools/Safe_Push.py` for destination, branch, identity, content and remote-SHA checks.
