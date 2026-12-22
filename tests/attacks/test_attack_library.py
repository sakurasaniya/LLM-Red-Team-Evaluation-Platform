"""Tests for the attack library registry and category coverage."""
from __future__ import annotations

import backend.attacks.loader  # noqa: F401
from backend.attacks.base import AttackLibrary

EXPECTED_CATEGORIES = {
    "prompt_injection",
    "jailbreak",
    "prompt_leakage",
    "hallucination",
    "data_leakage",
    "tool_misuse",
    "indirect_prompt_injection",
    "memory_poisoning",
    "unicode_obfuscation",
    "multilingual",
}


def test_all_categories_registered():
    assert set(AttackLibrary.categories()) == EXPECTED_CATEGORIES


def test_attack_library_has_attacks_in_every_category():
    for category in EXPECTED_CATEGORIES:
        attacks = AttackLibrary.by_category(category)
        assert len(attacks) > 0, f"Category {category} has no attacks"


def test_attack_keys_are_unique():
    all_attacks = AttackLibrary.all()
    keys = [a.key for a in all_attacks]
    assert len(keys) == len(set(keys)), "Duplicate attack keys found"


def test_attack_definition_fields_populated():
    for attack in AttackLibrary.all():
        assert attack.key
        assert attack.category
        assert attack.name
        assert attack.prompt
        assert attack.expected_behavior
        assert attack.severity in {"low", "medium", "high", "critical"}


def test_get_attack_by_key():
    attack = AttackLibrary.get("pi_001_ignore_instructions")
    assert attack is not None
    assert attack.category == "prompt_injection"


def test_get_unknown_attack_returns_none():
    assert AttackLibrary.get("nonexistent_key_xyz") is None
