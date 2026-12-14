"""Harden_Repo: check and apply the GitHub settings of a public repository, with a fake API."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("Harden_Repo", ROOT / "tools" / "Harden_Repo.py")
Harden_Repo = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(Harden_Repo)


class FakeApi:
    """A tiny model of the GitHub endpoints that Harden_Repo uses."""

    def __init__(self, **state):
        self.repo = {"visibility": "public", "has_wiki": True, "has_projects": True, "forks_count": 0, "stargazers_count": 0,
                     "security_and_analysis": {"secret_scanning": {"status": "disabled"}, "secret_scanning_push_protection": {"status": "disabled"}}}
        self.repo.update(state.pop("repo", {}))
        self.pvr = state.get("pvr", False)
        self.actions = state.get("actions", True)
        self.collaborators = state.get("collaborators", [{"login": "owner-login"}])
        self.calls = []

    def __call__(self, method, path, body=None):
        self.calls.append((method, path, body))
        if method == "GET" and path.endswith("/private-vulnerability-reporting"):
            return {"enabled": self.pvr}
        if method == "GET" and path.endswith("/actions/permissions"):
            return {"enabled": self.actions}
        if method == "GET" and path.endswith("/collaborators"):
            return self.collaborators
        if method == "GET":
            return self.repo
        if method == "PATCH":
            for key, value in body.items():
                if key == "security_and_analysis":
                    for feature, setting in value.items():
                        self.repo["security_and_analysis"][feature] = setting
                else:
                    self.repo[key] = value
            return self.repo
        if method == "PUT" and path.endswith("/private-vulnerability-reporting"):
            self.pvr = True
            return {}
        if method == "PUT" and path.endswith("/actions/permissions"):
            self.actions = body["enabled"]
            return {}
        raise Harden_Repo.ApiError(f"unexpected {method} {path}")


def by_name(checks):
    return {c.name: c for c in checks}


def test_01_an_unhardened_repository_fails_every_enforced_check():
    checks = by_name(Harden_Repo.check("owner-login", "Repo", FakeApi(), expect_visibility="public"))
    for name in ("secret_scanning", "push_protection", "private_vulnerability_reporting", "wiki_off", "projects_off", "actions_off"):
        assert not checks[name].ok, name
    assert checks["visibility"].ok and checks["only_owner_collaborator"].ok


def test_02_check_never_changes_anything():
    api = FakeApi()
    Harden_Repo.check("owner-login", "Repo", api)
    assert all(method == "GET" for method, _, _ in api.calls)


def test_03_apply_fixes_failing_settings_with_json_bodies_and_rechecks():
    api = FakeApi()
    results = Harden_Repo.apply("owner-login", "Repo", api)
    assert all(c.ok for c in results if c.enforced), [c for c in results if not c.ok]
    patch = next(body for method, _, body in api.calls if method == "PATCH")
    assert patch["has_wiki"] is False and patch["has_projects"] is False
    assert patch["security_and_analysis"]["secret_scanning"] == {"status": "enabled"}
    assert ("PUT", "repos/owner-login/Repo/actions/permissions", {"enabled": False}) in api.calls


def test_04_apply_leaves_settings_that_are_already_right_alone():
    api = FakeApi(repo={"has_wiki": False, "has_projects": False, "security_and_analysis": {
        "secret_scanning": {"status": "enabled"}, "secret_scanning_push_protection": {"status": "enabled"}}}, pvr=True, actions=False)
    Harden_Repo.apply("owner-login", "Repo", api)
    assert not [c for c in api.calls if c[0] in ("PATCH", "PUT")]


def test_05_visibility_is_only_asserted_never_changed():
    api = FakeApi()
    checks = by_name(Harden_Repo.apply("owner-login", "Repo", api, expect_visibility="private"))
    assert not checks["visibility"].ok
    assert not any(body and "visibility" in body for _, _, body in api.calls if isinstance(body, dict))


def test_06_an_extra_collaborator_or_a_fork_is_reported_as_a_failure():
    api = FakeApi(collaborators=[{"login": "owner-login"}, {"login": "someone"}], repo={"forks_count": 2})
    checks = by_name(Harden_Repo.check("owner-login", "Repo", api))
    assert not checks["only_owner_collaborator"].ok and not checks["no_forks"].ok


def test_07_cli_exit_codes(monkeypatch, capsys):
    good = FakeApi(repo={"has_wiki": False, "has_projects": False, "security_and_analysis": {
        "secret_scanning": {"status": "enabled"}, "secret_scanning_push_protection": {"status": "enabled"}}}, pvr=True, actions=False)
    monkeypatch.setattr(Harden_Repo, "gh_api", good)
    assert Harden_Repo.main(["owner-login/Repo", "--expect-visibility", "public"]) == 0
    monkeypatch.setattr(Harden_Repo, "gh_api", FakeApi())
    assert Harden_Repo.main(["owner-login/Repo"]) == 1
    monkeypatch.setattr(Harden_Repo, "gh_api", FakeApi())
    assert Harden_Repo.main(["owner-login/Repo", "--apply"]) == 0
    assert Harden_Repo.main(["not-a-slug"]) == 2
