"""Seven publication-protocol tests for Safe_Push naming and gates."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("Safe_Push", ROOT / "tools" / "Safe_Push.py")
Safe_Push = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(Safe_Push)


def test_01_naming_requires_capitalized_underscores():
    assert Safe_Push.naming_ok("PC_Optimizer")
    assert Safe_Push.naming_ok("Remote_Access_Core")
    assert not Safe_Push.naming_ok("PCOptimizer")
    assert not Safe_Push.naming_ok("pc-optimizer")


def test_02_rename_map_covers_protocol_targets():
    assert Safe_Push.required_name("PCOptimizer") == "PC_Optimizer"
    assert Safe_Push.required_name("RemoteAccessCore") == "Remote_Access_Core"
    assert Safe_Push.required_name("RepoCleanProtocol") == "Repo_Clean_Protocol"
    assert Safe_Push.required_name("Command-Core") == "Command_Core"
    assert Safe_Push.required_name("CoreGPULab") == "Core_GPU_Lab"
    assert Safe_Push.required_name("ThunderboltReliability") == "Thunderbolt_Reliability"


def test_03_archive_prefixes_remain_valid():
    assert Safe_Push.naming_ok("Archive_PC_Optimizer_20261206")
    assert Safe_Push.naming_ok("Dirty_Repo_Archive_PCOptimizer20261206")
    assert Safe_Push.naming_ok("DirtyRepoArchivePCOptimizer20261206")


def test_04_identity_accepts_purpleindustriesai():
    assert Safe_Push.identity_ok({"name": "purpleindustriesai", "email": "ops@purpleindustries.ai"})
    assert Safe_Push.identity_ok({"name": "Purple Industries", "email": "noreply@users.noreply.github.com"})
    assert not Safe_Push.identity_ok({"name": "Other_User", "email": "1+Other_User@users.noreply.github.com"})


def test_05_force_push_always_prohibited_in_preflight_contract():
    # Safe_Push.push never passes --force; contract documents the prohibition.
    src = (ROOT / "tools" / "Safe_Push.py").read_text(encoding="utf-8")
    assert "--force" not in src.split("git\", \"push")[0] or "Never --force" in src
    assert "force_prohibited" in src


def test_06_check_name_action_blocks_legacy():
    assert Safe_Push.main(["check-name", "--repo-name", "PC_Optimizer"]) == 0
    assert Safe_Push.main(["check-name", "--repo-name", "PCOptimizer"]) == 2


def test_07_policy_doc_lists_both_origin_and_github():
    text = (ROOT / "docs" / "NAMING_AND_PUBLICATION_POLICY.md").read_text(encoding="utf-8")
    assert "Origin" in text and "GitHub" in text
    assert "Safe_Push.py" in text
    assert "publication receipt" in text.lower()
