# Weekly Provider Review

Status: original documentation proposal. Model lane: Astra. Exact runtime model: unknown.

This guide describes a weekly, read only review of GitHub and Origin repository privacy, security and mirror evidence. It does not schedule or install a service. Use only existing authorized provider metadata interfaces and separately authorized owner supplied redacted receipts. **Origin direct integration is unsupported unless an authenticated documented route is independently verified.** A missing route is unknown, never an invitation to invent one.

## Review order

1. In a restricted owner ledger, identify the provider, intended repository, canonical source of truth, approved scope, exact commit and tree, observation time and intended visibility. Keep actual identifiers and receipts out of public reports, source, fixtures and indexes.
2. Inventory only authorized metadata and reviewed source paths. Separate current tree, reachable refs and history, author and committer identity, deleted content, release assets, issues and pull requests, published pages, large objects, access and Actions settings, and current dependency advisories. Record unknown or not applicable coverage explicitly, including reason in the restricted ledger. No broad account scans.
3. Classify new findings by verified evidence: suspected sensitive content, confirmed exposure, mismatch, stale evidence, unavailable coverage or no new observed finding. Do not repeat or test suspected secrets. Keep candidate triage separate from confirmed findings and remediation. For a potential exposure, stop new exposure and tell the authorized owner the category, affected scope, and approved provider revocation/rotation route without secret values.
4. Compare exact authorized GitHub and Origin commit and tree pins only when both refer to the same owner approved mirror scope and both are fresh enough for the declared review. An owner supplied receipt is not a direct provider observation. Equal pins support only the matching revision comparison; they do not establish settings, history, identities, access or complete privacy equivalence. Different pins require reconciliation by the owner; do not overwrite or resynchronize automatically. If scope, provenance or freshness is unknown, leave comparison unknown.
5. Maintain a concise private findings ledger with prior status, observation time, scope and proposed next action. Avoid repeatedly reporting unchanged findings unless evidence or owner action changes. Report any missing expected inspection explicitly. A clean status requires all applicable inspected coverage and separate settings evidence; no report claims absence of all leaks.
6. Produce the weekly redacted owner report. Keep privacy and security findings independent of any publication, visibility, history, permissions or credential operation. Review and approval of remediation are separate.

## Deliberate limits and anti features

No direct Origin connector assumed. No guessed endpoints, credential enrollment, login automation, secret capture, history rewrite, force push, repository visibility/access modifications, automatic mirroring, auto remediation, external posting or schedule creation in this guide. Do not copy actual private names, paths, refs, personal records, logs, internal graphs or metadata to public files. A public guide is never a repository clearance receipt.

## Receipt contract

[Fictional JSON receipt](Fictional_Receipt.json) and [schema](Receipt_Schema.json) illustrate maximum redacted fields. In a real restricted ledger retain source identity and coverage reasons privately. Public output should omit real identifiers and pins for private repositories, use only categories/counts and dates specifically cleared for sharing.

The schema validates shape only. A separate reviewer must check one record per provider, freshness against explicit review time, provider identity, same mirror scope, actual evidence provenance and exact pins. Missing or unavailable receipt has null time, reference, commit and tree, unknown visibility, unknown coverage and unknown result. A mirror comparison cannot turn an unverified source into an observed pass. Never reuse a fictional receipt as proof.

## Compatibility and related guidance

GitHub: ordinary supported authorized metadata review where connector available. Origin: owner supplied redacted receipt review only until supported direct access verified. Dots and Astra: read only authorized review, no automatic follow-up actions or access expansion. Qwen 4 35B: [review procedure](Qwen4_35B.md). Windows, Linux and macOS: documentation is portable; no native application, platform integration or tested schedule claimed.

See the existing [Git rules](../GIT_RULES.md), [audit checklist](../AuditChecklist.txt), [publication policy](../NAMING_AND_PUBLICATION_POLICY.md), [wiki](Wiki.md), [mind map](Mind_Map.md), and [index](Index.json). Official GitHub guidance: [sensitive data removal](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository), [Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository), [advisory database](https://github.com/advisories). Review applicability and date; never reproduce a vulnerability to establish exposure.
