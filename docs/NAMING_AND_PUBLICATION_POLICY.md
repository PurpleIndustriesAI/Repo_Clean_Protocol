# Purple Industries Naming and Publication Policy

Effective 2026-12-06. Applies to **Origin** and **GitHub** repositories.

## Repository naming

Capitalized words separated by underscores for both Origin and GitHub:

| Previous | Required |
| --- | --- |
| RemoteAccessCore | Remote_Access_Core |
| RepoCleanProtocol | Repo_Clean_Protocol |
| CommandCore / Command-Core | Command_Core |
| CoreGPULab | Core_GPU_Lab |
| PCOptimizer | PC_Optimizer |
| ThunderboltReliability | Thunderbolt_Reliability |

User-facing product names keep spaces (for example `Remote Access Core`, `PC Optimizer`, `Command Core`).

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
