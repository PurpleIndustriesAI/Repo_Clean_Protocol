# Repo Clean Protocol

An evidence first guide to reviewing, repairing, and publishing Git repositories. A review starts with read only inventory, records what it could establish, and keeps remediation and publication separate.

**Start with the [offline guide and table of contents](docs/index.html).** The [Git rules](docs/GIT_RULES.md) are the current policy. The [scope checklist](docs/AuditChecklist.txt) is suitable for an operator handoff.

## Work in order

1. Identify the authorized repository, exact revision, intended destination, and current visibility.
2. Review source, identity, reachable history, release files, and provider settings as separate gates.
3. Hold publication for any unresolved privacy, permission, provenance, or test gap. Preserve the prior state.
4. Prepare and independently test a scoped correction. Changes to visibility, history, access, or published releases have separate authorization.
5. Where an authorized release proceeds, verify the exact remote ref and download bytes. Record the outcome without personal data.

| Resource | Purpose |
| --- | --- |
| [Git rules](docs/GIT_RULES.md) | Scope, identity, privacy, repository changes, and release gates |
| [Naming and publication policy](docs/NAMING_AND_PUBLICATION_POLICY.md) | Repo names, private destinations, and release evidence |
| [Audit checklist](docs/AuditChecklist.txt) | Read only stage sequence and stopping conditions |
| [Weekly provider review](docs/Weekly_Provider_Review/README.md) | Redacted GitHub review and owner supplied Origin mirror evidence |
| [Agent skill](SKILL.md) | Review workflow for a human or an agent |
| [Qwen 4 35B guide](docs/QWEN_4_35B.md) | Step by step implementation and review contract |
| [LLM wiki](Wiki/Home.md), [mind map](Mind_Map.canvas), [catalog](docs/catalog.json) | Categorized navigation and indexed references |
| [Validator inventory](docs/VALIDATOR_INVENTORY.md) | Exact public tool source pins, safe local validation and research limits |
| [Change log](CHANGELOG.md) | Historical releases and unreleased notes |

## Tool status

The existing scanner, settings utility, push wrapper, and release builder are source references. The current documentation does not change or certify their behavior. Before using any on an actual repo, independently verify its exact revision, input boundary, privacy of output, settings authorization, and test receipt. A tool exit code alone cannot approve a push, verify disabled Actions, or establish that a release archive is clean.

Do not collect credentials or raw logs. Do not run historical repair recipes by default. If a credential may be exposed, use the approved provider route to revoke or rotate it without testing or reproducing it. Record only the category, affected coverage, and next authorized step.

Public visibility does not by itself grant redistribution rights or establish readiness. Keep licenses and legitimate upstream attribution intact, alongside evidence of coding and review model provenance.
