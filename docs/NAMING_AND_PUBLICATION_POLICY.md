# Naming and publication policy

This policy applies to the owner approved repositories on Origin and GitHub. See the [full Git rules](GIT_RULES.md) and [operator checklist](AuditChecklist.txt).

## Repository names

Use capitalized words separated by underscores, such as `Sample_Project` and `Sample_Release_Kit`. A single word product name or another spelling is allowed when expressly chosen by the owner. Product display names can use spaces. File names, package identifiers and externally specified platform identifiers follow the relevant format. Renames, redirects and remote changes require their own authorization. Keep any real rename map private.

## Archived repositories

Private is the default for new or retired repositories. Preserve authorized archives, original history and recovery assets unless deletion has separate approval. A neutral archival format is `Archive_Sample_Project_YYYYMMDD`. An existing public repository is not permission to publish new material or to change that repository's visibility.

## Posting, publication, and verification

1. Verify exact provider, owner, stable repository ID, destination ref, expected base and exposure scope.
2. Pass the separate source, identity, history, distribution, and settings gates. Verify Actions disabled before any authorized ref update under this policy; unknown or enabled settings hold the update.
3. Preserve licenses and ownership notices. Confirm local or native test coverage at the exact intended revision and platform; publish supporting docs, rollback and integrity values where authorized.
4. Make only the approved ordinary ref update. Do not force push, rewrite, deletion, collaborator changes or visibility changes inside the ordinary review flow.
5. Read back exact remote state independently. Verify attachment bytes, tag, commit, and outcomes separately. Preserve a redacted receipt. Do not count a draft or candidate as a release.

Public source may remain proprietary. Release source and assets separately only when the approved audience, licenses and actual bytes match. See [GitHub release concepts](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) and [repository licensing](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).
